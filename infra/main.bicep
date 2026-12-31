// Azure resources for the Student Management System.
// Deployed by infra/provision.sh. Both pipelines deploy to the web app created here.

@description('Azure region for every resource.')
param location string = resourceGroup().location

@description('Web app name. It becomes part of the public URL, so it must be globally unique.')
param appName string

@allowed(['F1', 'B1'])
@description('F1 is free (60 CPU minutes a day, sleeps when idle). B1 is billed hourly and stays awake.')
param sku string = 'F1'

@description('Image to run. The pipelines replace the starting image on their first deployment.')
param containerImage string

@description('OIDC subject of the GitHub Actions job that may deploy.')
param githubSubject string

@secure()
param secretKey string

@secure()
param adminPassword string

@description('Docker Hub account and a read-only token, used to pull the image.')
param dockerHubUsername string = ''

@secure()
param dockerHubToken string = ''

// Built-in role "Website Contributor": manage web apps, nothing else.
var websiteContributorRoleId = 'de139f84-1756-47ae-9be6-808fbbe84772'

var registrySettings = empty(dockerHubToken) ? [] : [
  { name: 'DOCKER_REGISTRY_SERVER_URL', value: 'https://index.docker.io/v1' }
  { name: 'DOCKER_REGISTRY_SERVER_USERNAME', value: dockerHubUsername }
  { name: 'DOCKER_REGISTRY_SERVER_PASSWORD', value: dockerHubToken }
]

// ---------- Monitoring ----------

resource logs 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: '${appName}-logs'
  location: location
  properties: {
    sku: { name: 'PerGB2018' }
    retentionInDays: 30
    // Stops collecting for the day after this much data, which caps the cost.
    workspaceCapping: { dailyQuotaGb: json('0.1') }
  }
}

resource insights 'Microsoft.Insights/components@2020-02-02' = {
  name: '${appName}-insights'
  location: location
  kind: 'web'
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: logs.id
  }
}

// ---------- Hosting ----------

resource plan 'Microsoft.Web/serverfarms@2023-12-01' = {
  name: '${appName}-plan'
  location: location
  kind: 'linux'
  sku: { name: sku }
  properties: { reserved: true } // "reserved" is Azure's flag for Linux
}

resource site 'Microsoft.Web/sites@2023-12-01' = {
  name: appName
  location: location
  kind: 'app,linux,container'
  properties: {
    serverFarmId: plan.id
    httpsOnly: true
    siteConfig: {
      linuxFxVersion: 'DOCKER|${containerImage}'
      alwaysOn: sku != 'F1' // not available on the free plan
      healthCheckPath: '/health'
      ftpsState: 'Disabled'
      minTlsVersion: '1.2'
      http20Enabled: true
      appSettings: concat([
        { name: 'WEBSITES_PORT', value: '8000' } // the port the container listens on
        { name: 'WEBSITES_ENABLE_APP_SERVICE_STORAGE', value: 'false' }
        { name: 'SECRET_KEY', value: secretKey }
        { name: 'ADMIN_USERNAME', value: 'admin' }
        { name: 'ADMIN_PASSWORD', value: adminPassword }
        { name: 'COOKIE_SECURE', value: 'true' }
        { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: insights.properties.ConnectionString }
      ], registrySettings)
    }
  }
}

// Turn off password-based publishing. Deployments use Entra ID identities only.
resource noFtpPassword 'Microsoft.Web/sites/basicPublishingCredentialsPolicies@2023-12-01' = {
  parent: site
  name: 'ftp'
  properties: { allow: false }
}

resource noScmPassword 'Microsoft.Web/sites/basicPublishingCredentialsPolicies@2023-12-01' = {
  parent: site
  name: 'scm'
  properties: { allow: false }
}

// Keep container output so "az webapp log tail" can show it.
resource fileLogs 'Microsoft.Web/sites/config@2023-12-01' = {
  parent: site
  name: 'logs'
  properties: {
    httpLogs: { fileSystem: { enabled: true, retentionInDays: 3, retentionInMb: 35 } }
  }
}

resource diagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: site
  name: 'to-log-analytics'
  properties: {
    workspaceId: logs.id
    logs: [
      { category: 'AppServiceConsoleLogs', enabled: true }  // what the app prints
      { category: 'AppServiceHTTPLogs', enabled: true }     // every request
      { category: 'AppServicePlatformLogs', enabled: true } // image pulls, starts, crashes
    ]
  }
}

// ---------- Identity for GitHub Actions: no stored password ----------

resource githubIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: '${appName}-github'
  location: location
}

resource githubTrust 'Microsoft.ManagedIdentity/userAssignedIdentities/federatedIdentityCredentials@2023-01-31' = {
  parent: githubIdentity
  name: 'github-production'
  properties: {
    issuer: 'https://token.actions.githubusercontent.com'
    subject: githubSubject
    audiences: ['api://AzureADTokenExchange']
  }
}

resource githubCanDeploy 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: site // this web app only
  name: guid(site.id, githubIdentity.id, websiteContributorRoleId)
  properties: {
    principalId: githubIdentity.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', websiteContributorRoleId)
  }
}

output webAppId string = site.id
output webAppUrl string = 'https://${site.properties.defaultHostName}'
output githubClientId string = githubIdentity.properties.clientId
