# Setup

Do these steps once, in order. One person does them; everyone should follow along, because each member has to be able to explain the whole process.

You need: Git, Docker, the [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli), the [GitHub CLI](https://cli.github.com), `jq`, and accounts on GitHub, Docker Hub and Azure.

## 1. GitHub

```bash
gh auth login
gh repo create student-management --public --source . --push
```

The first push starts the deployment workflow, which fails until step 4 is finished. That is expected.

Then add your team: repository **Settings > Collaborators > Add people**.

Protect `main`: **Settings > Branches > Add branch ruleset**, target `main`, and turn on *Require a pull request* (1 approval) and *Require status checks to pass* (`Lint and test`, `Build image`).

## 2. Docker Hub

1. Create a **public** repository named `student-management`.
2. Under **Account settings > Personal access tokens**, create a token with *Read & Write* access. Both pipelines publish with it.
3. Give it to GitHub. The command asks for the value, so it does not end up in your shell history:

```bash
gh secret set DOCKERHUB_TOKEN
```

## 3. Azure

```bash
az login
DOCKERHUB_USERNAME=<your-docker-hub-name> infra/provision.sh
```

The script shows what it will create and asks before it starts. It creates:

- a resource group, an App Service plan and the web app
- Log Analytics and Application Insights
- an identity for GitHub Actions that signs in with OIDC, so no Azure password is stored in GitHub
- a service principal for Jenkins that can manage only this web app
- the GitHub variables and Jenkins settings that the pipelines read

**Cost.** The default plan, `F1`, is free but limited to 60 CPU minutes a day, and the app sleeps when idle. `B1` stays awake and costs about 12 US dollars a month (0.017 per hour in East US, checked December 2026). Switch before the demonstration, and back afterwards:

```bash
SKU=B1 infra/provision.sh
SKU=F1 infra/provision.sh
```

**"No subscriptions found" at `az login`.** Signing in is not enough; the account also needs a subscription. Create one with [Azure for Students](https://azure.microsoft.com/free/students) (university email, no bank card) or the [free account](https://azure.microsoft.com/free) (needs a card), then run `az login` again. The free account works only once per person. If you have used it before, use Azure for Students, a teammate's subscription, or a pay-as-you-go subscription.

**Region errors.** Some subscriptions allow only some regions, and `SubscriptionIsOverQuotaForSku` means yours has no free-plan quota in that region. Remove the empty resource group with `az group delete --name student-management-rg`, then run the script again with another region, for example `LOCATION=centralindia`. In December 2026 a new pay-as-you-go subscription had free-plan quota in `centralindia`, `swedencentral` and `westus2`, but not in `eastus`.

**Permission errors at step 3/4.** Some universities do not let students create service principals. Use a personal Azure account, or ask the administrator to create one with the *Website Contributor* role on the web app, and save its ID and password as `jenkins/secrets/AZURE_CLIENT_ID` and `jenkins/secrets/AZURE_CLIENT_SECRET`.

## 4. First GitHub Actions deployment

```bash
gh workflow run "Deploy to Azure"
gh run watch
```

When it is green, open the public URL that the provisioning script printed.

## 5. Jenkins

```bash
jenkins/setup.sh
```

It asks for the Docker Hub token, then starts a controller and an agent in Docker. The first start downloads about 75 plugins and can take 5 to 20 minutes, depending on your connection. Open http://localhost:8080 and sign in as `admin` with the password in `jenkins/secrets/JENKINS_ADMIN_PASSWORD`.

The pipeline **Student Management System** already exists, because `jenkins/controller/jenkins.yaml` defines it. Jenkins checks GitHub every two minutes and builds any branch that changed.

If you change a file in `jenkins/secrets/` or `jenkins/.env`, apply it with `jenkins/setup.sh --force-recreate`.

### Why polling and not a webhook?

GitHub cannot reach a Jenkins server on `localhost`. Polling is the automated trigger here. On a server with a public address, install the *GitHub Branch Source* plugin and add a webhook to `https://<server>/github-webhook/`.

## 6. Remove everything after grading

This permanently deletes the web app and its logs, and stops all Azure charges:

```bash
az group delete --name student-management-rg
az ad sp delete --id "$(cat jenkins/secrets/AZURE_CLIENT_ID)"
docker compose -p student-management-jenkins down --volumes
```
