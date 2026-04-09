# 🎓 Grid-OS Demo Guide for Professor

## 🌐 LIVE PUBLIC DASHBOARD (Share This Link!)

### **https://grid-os-dashboard-2026.azurewebsites.net**

Anyone with this link can see the live dashboard with real-time theft detection!

---

## Alternative: Run Locally

Open PowerShell in the project folder and run:
```powershell
cd "c:\Users\chitc\Desktop\cloud_project 007"
python scripts/live_demo_dashboard.py
```

Then open your browser to: **http://localhost:8080**

---

## 📊 What to Show Your Professor

### 1. **Live Dashboard Features**
The dashboard shows real-time electricity theft detection with:
- **Total Events**: Count of all meter readings processed
- **Normal**: Legitimate meter readings
- **Theft Detected**: Anomalies caught by AI (approximately 3 every 30 seconds)
- **Detection Rate**: Percentage of thefts detected
- **Live Telemetry Feed**: Real-time meter data streaming
- **Theft Alerts Panel**: Detailed theft alerts with anomaly type

### 2. **Types of Theft Detected**
| Theft Type | Description | Detection Method |
|------------|-------------|------------------|
| **Meter Bypass** | Sudden 90-99% current drop | Isolation Forest |
| **Slow Drift** | Gradual voltage degradation | LSTM Autoencoder |

### 3. **Azure Services (All Green = Working)**
The bottom bar shows all Azure services:
- ✅ IoT Hub - Device ingestion
- ✅ Stream Analytics - Real-time processing
- ✅ Azure Functions - Serverless compute
- ✅ ML Endpoint - AI model inference
- ✅ Cosmos DB - Alert storage
- ✅ Data Lake - Historical storage
- ✅ SMS (ACS) - Alert notifications

---

## 🏗️ Architecture Explanation

```
Smart Meters → IoT Hub → Stream Analytics → Azure Functions → ML Endpoint → Cosmos DB
                                                     ↓
                                              Data Lake Gen2 → Power BI
```

**Lambda Architecture:**
- **Hot Path** (Real-time): IoT Hub → Stream Analytics → Functions → ML → Alerts
- **Cold Path** (Batch): IoT Hub → Data Lake → Power BI Analytics

---

## 💬 Key Talking Points

### Why This Project?
"Electricity theft causes $96 billion in global losses annually. Traditional detection methods are slow and expensive. Our system detects theft in **under 1 second**."

### Why Unsupervised Learning?
"We use Isolation Forest and LSTM Autoencoder because real theft data is **unlabeled**. The models learn normal patterns and flag deviations automatically."

### Why Azure?
"Azure provides enterprise-grade services: IoT Hub handles millions of devices, Cosmos DB offers global distribution with <10ms latency, and ML managed endpoints provide auto-scaling inference."

### Real-Time Detection
"Watch the dashboard - you'll see approximately 3 theft alerts every 30 seconds. Each alert shows:
- Meter ID
- Anomaly type (Bypass or Slow Drift)
- Voltage/Current readings
- Timestamp"

---

## 🔧 Other Demo Commands

### Test the Core Logic (No Cloud Required)
```powershell
python scripts/verify_logic.py
```

### Run Unit Tests
```powershell
python -m unittest discover -v tests
```

### Check Azure Connection (Optional)
```powershell
python scripts/unified_monitor.py
```

---

## 📱 Files to Reference

| File | Purpose |
|------|---------|
| `scripts/live_demo_dashboard.py` | Main demo script |
| `src/simulator/iot_simulator.py` | Smart meter simulation |
| `src/ml/train_advanced.py` | ML model training |
| `infrastructure/main.bicep` | Azure infrastructure |
| `demo-dashboard.html` | Static dashboard (backup) |

---

## ⚠️ Troubleshooting

**Port 8080 in use?**
```powershell
Stop-Process -Id (Get-NetTCPConnection -LocalPort 8080).OwningProcess
```

**Missing packages?**
```powershell
pip install -r requirements.txt
```

---

## 🎯 Demo Flow (5 minutes)

1. **Start dashboard** (30 sec): Run the command, open browser
2. **Explain architecture** (1 min): Point to Azure banner, services bar
3. **Watch live detection** (2 min): Let 3-4 thefts appear, explain anomaly types
4. **Highlight stats** (1 min): Show theft rate, detection latency
5. **Q&A** (30 sec): Answer questions about ML models, Azure services

---

**Good luck with your presentation!** 🚀
