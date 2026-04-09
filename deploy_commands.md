# Azure Deployment Commands for Enterprise Grid-OS

## Current Status: Ready to Deploy 🚀

### Step 1: Create Resource Group
```bash
az group create --name rg-grid-enterprise --location eastasia
```

### Step 2: Deploy Infrastructure (All Services)
```bash
az deployment group create \
  --resource-group rg-grid-enterprise \
  --template-file infrastructure/main.bicep \
  --parameters costProfile=production \
  --name main-deployment
```

### Step 3: Get Deployment Outputs
```bash
az deployment group show \
  --resource-group rg-grid-enterprise \
  --name main-deployment \
  --query "properties.outputs"
```

### Step 4: List Deployed Resources
```bash
az resource list --resource-group rg-grid-enterprise --output table
```

## Services Being Deployed:

1. **IoT Hub (S1)** - Smart meter telemetry ingestion
2. **Data Lake Storage Gen2** - Raw telemetry + processed data containers  
3. **Cosmos DB** - Alerts audit log with global distribution
4. **Azure ML Workspace** - Model training and managed endpoints
5. **Key Vault** - Secure secrets storage
6. **Application Insights** - Monitoring and diagnostics
7. **Azure Functions (Premium Plan)** - Serverless event processing
8. **Storage Account** - Function app storage

## Next Steps After Infrastructure:
- Deploy Stream Analytics job (requires UI configuration)
- Upload and deploy ML model 
- Deploy Function app code
- Register IoT devices
- Run simulator for verification

**Note**: This uses production tier (S1 IoT Hub, Premium Functions) for maximum performance.
Total estimated monthly cost: ~$160-200 USD depending on usage.