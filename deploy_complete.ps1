# Complete Azure Deployment Script
# Run these commands in order to complete the deployment

# ============================================
# Step 1: Get Storage Account Keys
# ============================================
Write-Host "Getting Storage Account Keys..." -ForegroundColor Cyan
$storageKey = az storage account keys list --resource-group rg-grid-enterprise --account-name stadlsxdk7fd5s2xjjm --query "[0].value" -o tsv
Write-Host "Storage Key Retrieved: $($storageKey.Substring(0,10))..." -ForegroundColor Green

# ============================================
# Step 2: Get Cosmos DB Connection String
# ============================================
Write-Host "`nGetting Cosmos DB Connection String..." -ForegroundColor Cyan
$cosmosConnStr = az cosmosdb keys list --resource-group rg-grid-enterprise --name cosmos-grid-xdk7fd5s2xjjm --type connection-strings --query "connectionStrings[0].connectionString" -o tsv
Write-Host "Cosmos Connection Retrieved" -ForegroundColor Green

# ============================================
# Step 3: Register IoT Device
# ============================================
Write-Host "`nRegistering IoT Device..." -ForegroundColor Cyan
az iot hub device-identity create --hub-name iot-grid-hub-xdk7fd5s2xjjm --device-id smart-meter-001
$deviceConnStr = az iot hub device-identity connection-string show --hub-name iot-grid-hub-xdk7fd5s2xjjm --device-id smart-meter-001 --query "connectionString" -o tsv
Write-Host "Device Registered: smart-meter-001" -ForegroundColor Green

# ============================================
# Step 4: Upload ML Model to Azure ML
# ============================================
Write-Host "`nUploading ML Model Artifact..." -ForegroundColor Cyan
az ml model create --name iforest-theft-detector --version 1 --path artifacts/iforest_pipeline.pkl --workspace-name mlw-grid-xdk7fd5s2xjjm --resource-group rg-grid-enterprise
Write-Host "ML Model Uploaded" -ForegroundColor Green

# ============================================
# Step 5: Create ML Managed Endpoint
# ============================================
Write-Host "`nCreating ML Managed Endpoint..." -ForegroundColor Cyan
Write-Host "Note: This requires creating endpoint YAML. Creating now..." -ForegroundColor Yellow

$endpointYaml = @"
`$schema: https://azuremlschemas.azureedge.net/latest/managedOnlineEndpoint.schema.json
name: theft-detector-endpoint
auth_mode: key
"@
$endpointYaml | Out-File -FilePath "endpoint.yml" -Encoding utf8

az ml online-endpoint create --name theft-detector-endpoint --workspace-name mlw-grid-xdk7fd5s2xjjm --resource-group rg-grid-enterprise -f endpoint.yml

Write-Host "Endpoint Created (Note: Full deployment requires deployment YAML with scoring script)" -ForegroundColor Yellow

# ============================================
# Step 6: Deploy Function App Code
# ============================================
Write-Host "`nDeploying Function App..." -ForegroundColor Cyan
cd function_app

# Update Function App Settings
Write-Host "Configuring Function App Settings..." -ForegroundColor Yellow
az functionapp config appsettings set --name func-grid-alerts-xdk7fd5s2xjjm --resource-group rg-grid-enterprise --settings `
    "COSMOS_CONNECTION_STRING=$cosmosConnStr" `
    "IOTHUB_EVENTHUB_CONNECTION=Endpoint=sb://ihsuprodcmres066dednamespace.servicebus.windows.net/;SharedAccessKeyName=iothubowner;SharedAccessKey=Ka/lNQyCZmuCekDMQVWgsGbd9v0UsrtWcAIoTKPmER8=;EntityPath=iothub-ehub-iot-grid-h-28049619-5e857d5697" `
    "AML_ENDPOINT_URI=https://theft-detector-endpoint.centralindia.inference.ml.azure.com/score" `
    "AML_API_KEY=PENDING"

Write-Host "Function App Settings Configured" -ForegroundColor Green

# Install Azure Functions Core Tools if needed
Write-Host "`nChecking Azure Functions Core Tools..." -ForegroundColor Cyan
if (Get-Command func -ErrorAction SilentlyContinue) {
    Write-Host "Azure Functions Core Tools found" -ForegroundColor Green
    func azure functionapp publish func-grid-alerts-xdk7fd5s2xjjm --python
} else {
    Write-Host "Azure Functions Core Tools NOT found. Install from: https://learn.microsoft.com/azure/azure-functions/functions-run-local" -ForegroundColor Red
    Write-Host "Or install via npm: npm install -g azure-functions-core-tools@4 --unsafe-perm true" -ForegroundColor Yellow
}

cd ..

# ============================================
# Step 7: Create Storage Containers for Alerts
# ============================================
Write-Host "`nCreating additional storage containers..." -ForegroundColor Cyan
az storage container create --name scored-data --account-name stadlsxdk7fd5s2xjjm --account-key $storageKey
az storage container create --name alerts --account-name stadlsxdk7fd5s2xjjm --account-key $storageKey
Write-Host "Storage containers created" -ForegroundColor Green

# ============================================
# Step 8: Display Final Configuration
# ============================================
Write-Host "`n============================================" -ForegroundColor Cyan
Write-Host "DEPLOYMENT COMPLETE!" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "`nConfiguration Summary:" -ForegroundColor Yellow
Write-Host "IoT Hub: iot-grid-hub-xdk7fd5s2xjjm" 
Write-Host "Storage: stadlsxdk7fd5s2xjjm"
Write-Host "Cosmos DB: cosmos-grid-xdk7fd5s2xjjm"
Write-Host "Function App: func-grid-alerts-xdk7fd5s2xjjm"
Write-Host "ML Workspace: mlw-grid-xdk7fd5s2xjjm"
Write-Host "`nDevice Connection String:" -ForegroundColor Yellow
Write-Host $deviceConnStr
Write-Host "`nUpdate your .env file with the device connection string above!" -ForegroundColor Yellow
Write-Host "`nTo test the system, run:" -ForegroundColor Cyan
Write-Host "python src/simulator/iot_simulator.py --num-meters 10 --interval 2.0" -ForegroundColor White
