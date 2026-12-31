#!/usr/bin/env bash
# Create or update the Azure resources and connect both pipelines to them.
# Safe to run again: it keeps the current secrets and the image that is live.
#
# Usage:    DOCKERHUB_USERNAME=you infra/provision.sh
# Optional: LOCATION=eastus  SKU=F1|B1  RESOURCE_GROUP=...  APP_NAME=...
#           DOCKERHUB_READ_TOKEN=...  (lets Azure pull with a read-only token)
# Needs:    az (signed in), gh (signed in, inside the GitHub clone), jq, openssl
set -euo pipefail
cd "$(dirname "$0")/.."

fail() { echo "ERROR: $*" >&2; exit 1; }
for tool in az gh jq openssl; do
  command -v "$tool" >/dev/null || fail "$tool is not installed."
done

# Settings from the last run (git ignores this file). Values you pass in now win.
settings=infra/.env
if [ -f "$settings" ]; then
  while IFS='=' read -r key value; do
    [ -n "${!key:-}" ] || printf -v "$key" '%s' "$value"
  done < "$settings"
fi

: "${DOCKERHUB_USERNAME:?Set DOCKERHUB_USERNAME to your Docker Hub account name}"
LOCATION=${LOCATION:-eastus}
SKU=${SKU:-F1}
RESOURCE_GROUP=${RESOURCE_GROUP:-student-management-rg}
APP_NAME=${APP_NAME:-student-mgmt-$(openssl rand -hex 3)}
SECRET_KEY=${SECRET_KEY:-$(openssl rand -hex 32)}
ADMIN_PASSWORD=${ADMIN_PASSWORD:-$(openssl rand -hex 12)}

subscription=$(az account show --query id --output tsv) || fail "Run 'az login' first."
tenant=$(az account show --query tenantId --output tsv)
repo=$(gh repo view --json nameWithOwner --jq .nameWithOwner) || fail "Push this project to GitHub first."

# GitHub puts numeric IDs in the token subject of repositories created after
# 15 July 2026. Ask GitHub for the exact prefix instead of assembling it.
oidc_prefix=$(gh api "repos/$repo/actions/oidc/customization/sub" --jq '.sub_claim_prefix // empty')
github_subject="${oidc_prefix:-repo:$repo}:environment:production"

echo "Subscription:   $(az account show --query name --output tsv)"
echo "Resource group: $RESOURCE_GROUP ($LOCATION)"
echo "Web app:        $APP_NAME, plan $SKU"
echo "GitHub repo:    $repo"
if [ "${CONFIRM:-}" != "yes" ]; then
  read -r -p "Create or update these resources? [y/N] " answer
  [ "$answer" = "y" ] || fail "Cancelled. Nothing was changed."
fi

umask 077
{
  printf '%s=%s\n' LOCATION "$LOCATION" SKU "$SKU" RESOURCE_GROUP "$RESOURCE_GROUP" \
    APP_NAME "$APP_NAME" DOCKERHUB_USERNAME "$DOCKERHUB_USERNAME" \
    SECRET_KEY "$SECRET_KEY" ADMIN_PASSWORD "$ADMIN_PASSWORD"
} > "$settings"

echo "1/4 Azure resources"
for provider in Microsoft.Web Microsoft.Insights Microsoft.OperationalInsights Microsoft.ManagedIdentity; do
  az provider register --namespace "$provider" --wait --output none
done
az group create --name "$RESOURCE_GROUP" --location "$LOCATION" --output none

app_path="/subscriptions/$subscription/resourceGroups/$RESOURCE_GROUP/providers/Microsoft.Web/sites/$APP_NAME"
live=$(az rest --method get --url "https://management.azure.com$app_path/config/web?api-version=2023-12-01" \
  --query properties.linuxFxVersion --output tsv 2>/dev/null || true)
image=${live#DOCKER|}
image=${image:-mcr.microsoft.com/azuredocs/aci-helloworld:latest}

# Pass values in a private temporary file: command lines are visible to other processes.
parameters=$(mktemp)
trap 'rm -f "$parameters"' EXIT
jq -n --arg appName "$APP_NAME" --arg sku "$SKU" --arg containerImage "$image" \
  --arg githubSubject "$github_subject" --arg secretKey "$SECRET_KEY" \
  --arg adminPassword "$ADMIN_PASSWORD" --arg dockerHubUsername "$DOCKERHUB_USERNAME" \
  --arg dockerHubToken "${DOCKERHUB_READ_TOKEN:-}" \
  '{"$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentParameters.json#",
    contentVersion: "1.0.0.0",
    parameters: ($ARGS.named | map_values({value: .}))}' > "$parameters"
deploy() {
  az deployment group create --resource-group "$RESOURCE_GROUP" --name main \
    --template-file infra/main.bicep --parameters "@$parameters" \
    --query properties.outputs --output json
}
# On a first run Azure can say the web app it just created was not found.
outputs=$(deploy) || {
  echo "The deployment failed. Trying once more in 30 seconds." >&2
  sleep 30
  outputs=$(deploy)
}
app_id=$(jq -r .webAppId.value <<<"$outputs")
app_url=$(jq -r .webAppUrl.value <<<"$outputs")

echo "2/4 GitHub Actions: 'production' environment and variables (no Azure password is stored)"
gh api --method PUT "repos/$repo/environments/production" --input - >/dev/null <<'JSON'
{"deployment_branch_policy": {"protected_branches": false, "custom_branch_policies": true}}
JSON
# Only main may deploy. GitHub answers with an error when the rule already exists.
gh api --method POST "repos/$repo/environments/production/deployment-branch-policies" \
  -f name=main >/dev/null 2>&1 || true
policies=$(gh api "repos/$repo/environments/production/deployment-branch-policies" \
  --jq '.branch_policies[].name')
grep -qx main <<<"$policies" || fail "Could not limit 'production' to main."
gh variable set AZURE_CLIENT_ID --body "$(jq -r .githubClientId.value <<<"$outputs")"
gh variable set AZURE_TENANT_ID --body "$tenant"
gh variable set AZURE_SUBSCRIPTION_ID --body "$subscription"
gh variable set AZURE_RESOURCE_GROUP --body "$RESOURCE_GROUP"
gh variable set AZURE_WEBAPP_NAME --body "$APP_NAME"
gh variable set AZURE_WEBAPP_URL --body "$app_url"
gh variable set DOCKERHUB_USERNAME --body "$DOCKERHUB_USERNAME"

echo "3/4 Jenkins: service principal limited to this web app"
mkdir -p jenkins/secrets
if [ ! -s jenkins/secrets/AZURE_CLIENT_SECRET ]; then
  principal=$(az ad sp create-for-rbac --name "$APP_NAME-jenkins" \
    --role "Website Contributor" --scopes "$app_id" --only-show-errors --output json)
  jq -j .appId <<<"$principal" > jenkins/secrets/AZURE_CLIENT_ID
  jq -j .password <<<"$principal" > jenkins/secrets/AZURE_CLIENT_SECRET
fi
printf '%s' "$tenant" > jenkins/secrets/AZURE_TENANT_ID
cat > jenkins/.env <<SETTINGS
GITHUB_REPO_URL=https://github.com/$repo.git
DOCKERHUB_USERNAME=$DOCKERHUB_USERNAME
AZURE_RESOURCE_GROUP=$RESOURCE_GROUP
AZURE_WEBAPP_NAME=$APP_NAME
AZURE_WEBAPP_URL=$app_url
SETTINGS

echo "4/4 Done"
echo "Public URL:     $app_url (works after the first pipeline deployment)"
echo "Admin sign-in:  user 'admin', password in $settings"
