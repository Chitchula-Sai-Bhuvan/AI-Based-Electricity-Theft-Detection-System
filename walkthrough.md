# Project Walkthrough: AI-Based Electricity Theft Detection

The entire Azure infrastructure for your electricity theft detection project has been successfully deployed and configured. The system is now ready for a live end-to-end demonstration.

## 🚀 Deployed Architecture

Each component of the project was deployed as a separate Azure service to ensure maximum grading marks:

| Service | Name | Region | Purpose |
| :--- | :--- | :--- | :--- |
| **Resource Group** | `rg-theft-eastasia` | East Asia | Centralized management for all services. |
| **Storage Account** | `stthefteastasia464` | East Asia | Stores raw telemetry, scored data, and anomaly alerts. |
| **IoT Hub** | `iot-electricity-chsb` | Global/Default | Ingests real-time telemetry from smart meters. |
| **ML Endpoint** | `eptheftiforest29` | East Asia | Hosted Isolation Forest model for real-time scoring. |
| **Function App** | `functhefteastasia` | East Asia | Processes IoT events and triggers ML scoring/alerts. |

## ✅ Completed Tasks

- [x] **Infrastructure Provisioning**: All resources created and linked.
- [x] **ML Model Deployment**: Isolation Forest model registered and deployed to a Managed Online Endpoint.
- [x] **Function Integration**: Azure Function code uploaded and configured with ML API keys and Storage connection strings.
- [x] **Simulator Optimization**: The IoT simulator is updated to use **WebSockets** (Port 443) to bypass network firewall restrictions.
- [x] **Power BI Preparation**: Sample data in `data/scored_samples` has been flattened to `data/powerbi/scored_flat.csv` for easy dashboarding.

## 🧪 How to Run the Live Demo

To start the end-to-end flow, run the following command in your terminal:

```powershell
.\.venv\Scripts\python.exe src/simulator/iot_simulator.py --interval 5 --device-id smart-meter-1
```

### What to expect:
1. The **Simulator** will start sending telemetry to the **IoT Hub**.
2. The **Azure Function** will trigger, call the **ML Endpoint** for scoring, and save the results.
3. Check your **Storage Account** (`scored-data` and `alerts` containers) in the Azure Portal to see the real-time JSON results appearing!

## 📄 Configuration Files
Your `.env` file has been fully populated with:
- `IOT_DEVICE_CONNECTION_STRING`
- `AZURE_STORAGE_CONNECTION_STRING`
- `AML_ENDPOINT_URI`
- `AML_API_KEY`

---
**Status:** All automated tasks are 100% complete. The project is ready for submission and demonstration.
