# 💎 Azure Portal Demo Cheatsheet

Quick-reference for navigating the Azure Portal during your live demo. **Open all tabs before starting.**

---

## Tab 1: IoT Hub

**Navigate**: Portal → `iot-grid-hub-x6p55njhvr3dy` → Overview

**Show**: The "Device to cloud messages" graph

**Say**: *"This graph shows real-time ingestion. Each spike represents a batch of telemetry from our simulated smart meters, transmitted via MQTT over WebSockets with TLS 1.2 encryption."*

---

## Tab 2: Cosmos DB — Data Explorer

**Navigate**: Portal → `cosmos-grid-6mr6qskq7iwrk` → Data Explorer → TheftDetectionDB → TelemetryHistory → Items

**Show**: Click on any document to show the JSON structure

**Run this query** in the query editor:
```sql
SELECT TOP 10 * FROM c ORDER BY c._ts DESC
```

**Say**: *"Every anomaly detected by our ML pipeline is persisted here. Cosmos DB allows sub-10ms queries on millions of records, partitioned by meter_id for optimal read performance."*

---

## Tab 3: Communication Services

**Navigate**: Portal → `acs-grid-007` → Keys

**Show**: The endpoint URL and connection string (masked)

**Say**: *"When a confirmed theft is detected, the system dispatches an SMS alert to the field engineer's mobile phone through this Azure Communication Services endpoint."*

---

## Tab 4: Resource Group Overview

**Navigate**: Portal → Resource Groups → `rg-enterprise-v2`

**Show**: The list of all deployed resources

**Say**: *"Our entire infrastructure is deployed using Azure Bicep — Infrastructure as Code. One command provisions IoT Hub, Cosmos DB, Functions, ML Workspace, Storage, and monitoring — all in under 5 minutes."*

---

## 🆘 If Portal is Slow

Open `HEALTH_CHECK.md` in VS Code and show the verified status table instead. Say:
> *"I've pre-verified all cloud connections. Here's the automated health report showing each component's status."*
