// main.bicep
// Enterprise IoT Electricity Theft Detection System Infrastructure

@description('The location for all resources. Defaults to resource group location.')
param location string = resourceGroup().location

@description('A unique suffix for resource names')
param uniqueSuffix string = uniqueString(resourceGroup().id, 'v3')

@description('Cost profile for deployment. "student" uses cheaper tiers (F1/Consumption). "production" uses standard/premium tiers.')
@allowed([
  'student'
  'production'
])
param costProfile string = 'production'

var iotHubSkuName = costProfile == 'production' ? 'S1' : 'B1'
var iotHubSkuCapacity = costProfile == 'production' ? 1 : 1
var functionPlanSku = costProfile == 'production' ? 'EP1' : 'Y1' // Elastic Premium vs Consumption
var cosmosDbTier = costProfile == 'production' ? 'Standard' : 'Free'

var storageAccountName = 'stadls${uniqueSuffix}'
var iotHubName = 'iot-grid-hub-${uniqueSuffix}'
var funcAppName = 'func-grid-alerts-${uniqueSuffix}'
var appInsightsName = 'appi-grid-${uniqueSuffix}'
var cosmosDbName = 'cosmos-grid-${uniqueSuffix}'
var asJobName = 'asa-grid-processor-${uniqueSuffix}'
var mlWorkspaceName = 'mlw-grid-${uniqueSuffix}'

// 1. Data Lake Storage Gen2
resource storageAccount 'Microsoft.Storage/storageAccounts@2022-09-01' = {
  name: storageAccountName
  location: location
  sku: {
    name: 'Standard_LRS'
  }
  kind: 'StorageV2'
  properties: {
    // isHnsEnabled: true - Disabled as IoT Hub custom routes cannot write directly to HNS enabled storage natively on Basic tier
  }
}

// Containers
resource blobService 'Microsoft.Storage/storageAccounts/blobServices@2022-09-01' = {
  parent: storageAccount
  name: 'default'
}

resource rawContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2022-09-01' = {
  parent: blobService
  name: 'raw-telemetry'
}

resource processedContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2022-09-01' = {
  parent: blobService
  name: 'processed-data'
}

// 2. Azure IoT Hub
resource iotHub 'Microsoft.Devices/IotHubs@2021-07-02' = {
  name: iotHubName
  location: location
  sku: {
    name: iotHubSkuName
    capacity: iotHubSkuCapacity
  }
  properties: {
    eventHubEndpoints: {
      events: {
        retentionTimeInDays: 1
        partitionCount: 2
      }
    }
    routing: {
      endpoints: {
        storageContainers: [
          {
            connectionString: 'DefaultEndpointsProtocol=https;AccountName=${storageAccount.name};AccountKey=${storageAccount.listKeys().keys[0].value};EndpointSuffix=core.windows.net'
            containerName: rawContainer.name
            name: 'RawStorageEndpoint'
            batchFrequencyInSeconds: 60
            maxChunkSizeInBytes: 10485760
            encoding: 'JSON'
          }
        ]
      }
      routes: [
        {
          name: 'ColpathRoute'
          source: 'DeviceMessages'
          condition: 'true'
          endpointNames: [
            'RawStorageEndpoint'
          ]
          isEnabled: true
        }
      ]
    }
  }
}

// 3. Azure Cosmos DB (For Analytics & Alerts Audit)
resource cosmosDb 'Microsoft.DocumentDB/databaseAccounts@2023-04-15' = {
  name: cosmosDbName
  location: location
  kind: 'GlobalDocumentDB'
  properties: {
    databaseAccountOfferType: 'Standard'
    locations: [
      {
        locationName: location
        failoverPriority: 0
      }
    ]
    enableFreeTier: false
  }
}

resource database 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases@2023-04-15' = {
  parent: cosmosDb
  name: 'GridTelemetryDB'
  properties: {
    resource: {
      id: 'GridTelemetryDB'
    }
  }
}

resource container 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2023-04-15' = {
  parent: database
  name: 'Alerts'
  properties: {
    resource: {
      id: 'Alerts'
      partitionKey: {
        paths: [
          '/meter_id'
        ]
        kind: 'Hash'
      }
    }
  }
}

// 4. Azure Machine Learning Workspace
resource keyVault 'Microsoft.KeyVault/vaults@2023-02-01' = {
  name: 'kv-${uniqueSuffix}'
  location: location
  properties: {
    tenantId: subscription().tenantId
    sku: {
      family: 'A'
      name: 'standard'
    }
    accessPolicies: []
  }
}

resource appInsights 'Microsoft.Insights/components@2020-02-02' = {
  name: appInsightsName
  location: location
  kind: 'web'
  properties: {
    Application_Type: 'web'
  }
}

resource mlWorkspace 'Microsoft.MachineLearningServices/workspaces@2022-10-01' = {
  name: mlWorkspaceName
  location: location
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    friendlyName: 'Grid OS ML Workspace'
    storageAccount: storageAccount.id
    keyVault: keyVault.id
    applicationInsights: appInsights.id
  }
}

// Stream Analytics requires complex inline topology validation in ARM. It will be created via UI.

// 6. Azure Functions (Hot Path Orchestration)
resource hostingPlan 'Microsoft.Web/serverfarms@2022-03-01' = {
  name: 'plan-grid-${uniqueSuffix}'
  location: location
  sku: {
    name: functionPlanSku
    tier: costProfile == 'production' ? 'ElasticPremium' : 'Dynamic'
  }
  properties: {
    reserved: true // Linux
  }
}

resource functionApp 'Microsoft.Web/sites@2022-03-01' = {
  name: funcAppName
  location: location
  kind: 'functionapp,linux'
  properties: {
    serverFarmId: hostingPlan.id
    siteConfig: {
      pythonVersion: '3.10'
      appSettings: [
        {
          name: 'AzureWebJobsStorage'
          value: 'DefaultEndpointsProtocol=https;AccountName=${storageAccount.name};AccountKey=${storageAccount.listKeys().keys[0].value};EndpointSuffix=core.windows.net'
        }
        {
          name: 'FUNCTIONS_EXTENSION_VERSION'
          value: '~4'
        }
        {
          name: 'FUNCTIONS_WORKER_RUNTIME'
          value: 'python'
        }
        {
          name: 'APPLICATIONINSIGHTS_CONNECTION_STRING'
          value: appInsights.properties.ConnectionString
        }
        {
          name: 'COSMOS_CONNECTION_STRING'
          value: cosmosDb.listConnectionStrings().connectionStrings[0].connectionString
        }
        {
          name: 'IOT_HUB_EVENTHUB_ENDPOINT'
          value: 'Endpoint=${iotHub.properties.eventHubEndpoints.events.endpoint};SharedAccessKeyName=iothubowner;SharedAccessKey=${iotHub.listKeys().value[0].primaryKey};EntityPath=${iotHub.properties.eventHubEndpoints.events.path}'
        }
      ]
    }
  }
}

output iotHubConnectionString string = 'HostName=${iotHub.name}.azure-devices.net;SharedAccessKeyName=iothubowner;SharedAccessKey=${iotHub.listKeys().value[0].primaryKey}'
output functionAppName string = functionApp.name
output cosmosEndpoint string = cosmosDb.properties.documentEndpoint
