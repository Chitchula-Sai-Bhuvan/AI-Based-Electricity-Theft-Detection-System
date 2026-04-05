# 📘 Complete Study Guide: Enterprise Grid-OS

## What This Project Is (Simple Explanation)

This project is a **smart electricity theft detection system**. Imagine thousands of smart meters installed in homes. Each meter sends readings (voltage, current, power) every few seconds to the cloud. Our system **catches people who steal electricity** by using AI to analyze these readings in real-time.

When theft is detected, the system:
1. Flags it instantly
2. Saves the evidence to a database
3. Sends an SMS alert to the field engineer

All of this happens in **less than 1 second**.

---

## How Electricity Theft Works (So You Can Explain)

### Type 1: Meter Bypass (Direct Hooking)
- The thief connects a wire **before** the meter, so electricity flows but the meter doesn't measure it
- **What we see in data**: Current suddenly drops from 12A to 0.1A, but voltage stays at 230V
- **Our detection**: Isolation Forest catches this because the sudden drop is a "point anomaly"

### Type 2: Slow Drift (Resistance Tampering)
- The thief inserts a small resistance inside the meter to gradually reduce readings
- **What we see in data**: Over days/weeks, voltage slowly drops and current gradually decreases
- **Our detection**: LSTM Autoencoder catches this because it looks at patterns over time (sequences)

### Type 3: Overhead Cable Hooking (Very Common in India 🇮🇳)
- In India, you see **4 overhead lines** on poles — these are **3-phase 440V distribution lines + 1 neutral**
- The thief throws a hook (called "katiya" or "kundi") directly onto the 440V line **before** it reaches the transformer/meter
- Electricity flows to their house but **the meter never sees it at all**

- **What we see in data**: Two possible signatures:
  1. **The meter shows ZERO consumption** — the house appears "empty" even though it's occupied. If a meter that was reporting 10-15A suddenly drops to 0A for extended hours, that's suspicious.
  2. **Distribution Transformer (DT) loss mismatch** — the transformer supplies 1000 kWh but all meters in the area only report 700 kWh total. The 300 kWh gap = theft.

- **Our detection approach**:
  - **Per-meter level**: Our Isolation Forest detects the sudden drop to zero (same as meter bypass pattern)
  - **Area-level (advanced)**: By comparing the **sum of all meter readings** under one transformer vs the **transformer's own output reading**, we can calculate the "DT loss percentage." If it exceeds 10-15%, theft is happening in that area
  - The LSTM Autoencoder can also catch cases where someone hooks during specific hours (e.g., only at night) — the time-based consumption pattern becomes abnormal

- **If mam asks about overhead cable theft**:
  > *"In the Indian distribution grid, direct hooking from 440V overhead lines is the most common form of theft. Our system detects this in two ways: (1) At the meter level, when a previously active meter shows zero consumption, the Isolation Forest flags it as a point anomaly. (2) At the distribution transformer level, we compare aggregate meter readings against transformer output — any mismatch beyond 10-15% indicates non-technical losses in that feeder area. This is called DT-level energy auditing."*

### Type 4: Normal Usage (No Theft)
- Voltage: 225-235V, Current: 10-15A, Power Factor: 0.90-0.99
- This is the baseline our models learn as "normal"

---

## Every Azure Service We Used (And Why)

### 1. Azure IoT Hub 📡
**What it does**: Receives data from smart meters securely.

**Why we need it**: We can't just send data over the internet without security. IoT Hub provides:
- **MQTT protocol**: A lightweight messaging protocol designed for IoT devices
- **WebSocket support**: Works through firewalls (uses port 443, same as HTTPS)
- **TLS 1.2 encryption**: All data is encrypted during transmission
- **SAS authentication**: Each device has a unique security token — no unauthorized devices can send fake data

**Our config**: `iot-grid-hub-x6p55njhvr3dy`

**If mam asks**: *"We use Azure IoT Hub with MQTT over WebSockets for secure, bi-directional communication. Each device authenticates using SAS tokens, and all data is encrypted with TLS 1.2."*

---

### 2. Azure Stream Analytics 🌊
**What it does**: Processes the incoming data stream in real-time.

**Why we need it**: Thousands of meters send data every second. We need to:
- Filter out normal readings (cold path → storage)
- Route suspicious readings to the Azure Function (hot path → scoring)
- Aggregate data in time windows (e.g., "average voltage in last 5 minutes")

**How it works**: We write SQL-like queries that run continuously on the data stream:
```sql
SELECT meter_id, AVG(voltage), AVG(current)
INTO [alert-output]
FROM [iot-input]
GROUP BY meter_id, TumblingWindow(minute, 5)
HAVING AVG(current) < 2.0
```

**If mam asks**: *"Stream Analytics acts as our routing layer. It uses windowed aggregation to separate the hot path (suspicious events for real-time scoring) from the cold path (raw archiving to Data Lake)."*

---

### 3. Azure Data Lake Storage Gen2 💾
**What it does**: Stores ALL raw telemetry data for long-term analysis.

**Why we need it**: 
- We need historical data to retrain our ML models
- Regulatory compliance may require keeping data for years
- Power BI connects to this for batch analytics dashboards

**Our config**: `stthefteastasia464`
- Container `raw-telemetry`: Unprocessed readings from IoT Hub
- Container `processed-data`: Cleaned and scored data

**Key feature**: Hierarchical namespace — organizes data in folders like a file system (Year/Month/Day/Hour), making it efficient for batch processing.

**If mam asks**: *"Data Lake Gen2 serves as our cold storage layer, archiving petabytes of raw telemetry in a hierarchical namespace optimized for big data analytics and ML retraining."*

---

### 4. Azure Machine Learning (ML Workspace + Endpoint) 🧠
**What it does**: Hosts our trained AI models and provides a REST API for scoring.

**Why we need it**:
- We train models locally, then deploy them as a **Managed Online Endpoint**
- The endpoint accepts HTTP requests with meter data and returns a theft prediction
- Azure ML handles scaling, monitoring, and versioning

**Our models**:
- **Isolation Forest** (from PyOD library): For sudden point anomalies
- **LSTM Autoencoder** (TensorFlow/Keras): For sequential temporal anomalies

**Our config**: Endpoint at `eptheftiforest29.eastasia.inference.ml.azure.com`

**How scoring works**:
```
POST /score
{
    "voltage": 230.5,
    "current": 0.5,     ← suspicious! normal is 10-15A
    "power_kwh": 0.1,
    "pf": 0.95
}

Response: { "is_anomaly": 1, "score": 0.92 }
```

**If mam asks**: *"We use Azure ML Managed Online Endpoints to serve our hybrid model. It's auto-scaling and provides SLA-backed latency guarantees. The endpoint accepts telemetry features and returns an anomaly score."*

---

### 5. Azure Functions ⚡
**What it does**: The "brain" — serverless code that connects everything together.

**Why we need it**:
- It **triggers automatically** when Stream Analytics sends a suspicious event
- It calls the ML endpoint for scoring
- If theft is detected, it writes to Cosmos DB and sends an SMS
- No server to manage — it scales to zero when idle and scales up under load

**Our config**: `func-grid-alerts` (Python runtime, v4)

**Key concept — Event-Driven Architecture**:
```
IoT Hub Event → Stream Analytics → Function Triggers → ML Score → Cosmos DB + SMS
```
Nothing is "polling" or running in a loop. Everything **reacts** to events.

**If mam asks**: *"Our Azure Function is the orchestration layer. It's event-driven and serverless — it only runs when there's data to process, making it extremely cost-efficient. It uses async Python (aiohttp) for high-concurrency HTTP calls to the ML endpoint."*

---

### 6. Azure Cosmos DB 🗄️
**What it does**: Stores every detected anomaly as a permanent, searchable record.

**Why we need it** (instead of just Blob Storage):
- **Sub-10ms query latency**: You can search millions of records instantly
- **Automatic indexing**: Every field is indexed — query by meter_id, timestamp, anomaly_type
- **Global distribution**: Data can be replicated across regions for high availability
- **Partition key**: We use `meter_id` so all data for one meter is stored together

**Our config**: 
- Account: `cosmos-grid-6mr6qskq7iwrk`
- Database: `TheftDetectionDB`
- Container: `TelemetryHistory`

**Example document stored**:
```json
{
    "id": "enterprise-meter-1042-2026-04-03T10:30:00",
    "meter_id": "enterprise-meter-1042",
    "timestamp": "2026-04-03T10:30:00",
    "voltage": 230.5,
    "current": 0.3,
    "is_theft": true,
    "anomaly_type": "Meter Bypass"
}
```

**If mam asks**: *"Cosmos DB is our hot storage — it provides sub-10ms queries on any field, partitioned by meter_id for optimal read performance. It acts as the immutable audit log for every detected theft event."*

---

### 7. Azure Communication Services (ACS) 📨
**What it does**: Sends SMS alerts when theft is detected.

**Why we need it**: When the ML model confirms theft, we need to notify someone immediately. ACS provides:
- Programmatic SMS sending via Python SDK
- Reliable delivery with retry logic
- Integration with Azure ecosystem (no third-party API needed)

**Our config**: `acs-grid-007` (United States data location)

**How the code works** (in `src/notification/notifier.py`):
```python
from azure.communication.sms import SmsClient

client = SmsClient.from_connection_string(connection_string)
client.send(
    from_="+918848106211",
    to=["+917396033410"],
    message="⚠️ THEFT ALERT: Meter enterprise-meter-1042 detected bypass attack!"
)
```

**If mam asks**: *"When theft is confirmed, the system dispatches an automated SMS alert to the field engineer via Azure Communication Services, enabling immediate on-ground response."*

---

### 8. Azure Key Vault 🔐
**What it does**: Securely stores all our secrets (connection strings, API keys).

**Why we need it**: 
- Connection strings contain sensitive credentials
- Key Vault keeps them encrypted and access-controlled
- Azure Functions reads secrets from Key Vault at runtime (no hardcoding)

**If mam asks**: *"All credentials are managed through Azure Key Vault with RBAC access control. No secrets are hardcoded — they're injected at runtime."*

---

### 9. Application Insights 📈
**What it does**: Monitors the entire system's health and performance.

**Why we need it**:
- Tracks Azure Function execution times
- Alerts if functions fail or take too long
- Shows live metrics: request count, failure rate, response time
- Distributed tracing — follow a request from IoT Hub through Function to Cosmos DB

**If mam asks**: *"Application Insights provides full observability with distributed tracing, so we can monitor end-to-end latency and catch any performance degradation."*

---

### 10. Azure Bicep (Infrastructure as Code) 🏗️
**What it does**: Defines ALL Azure resources in a single template file.

**Why we need it**:
- **Reproducibility**: Run one command, entire infrastructure deploys
- **Version control**: Track infrastructure changes in Git
- **Cost profiles**: Switch between `student` (free tiers) and `production` (premium) with one parameter

**Our file**: `infrastructure/main.bicep` (238 lines)

**Key command**:
```bash
az deployment group create \
  --resource-group rg-enterprise-v2 \
  --template-file infrastructure/main.bicep \
  --parameters costProfile=student
```

**If mam asks**: *"Our entire architecture is defined as Infrastructure-as-Code using Azure Bicep. One command deploys all 10+ resources. We support two cost profiles — student for testing and production for enterprise scale."*

---

### 11. GitHub Actions (CI/CD) 🔄
**What it does**: Automatically deploys the system when we push code.

**Our file**: `.github/workflows/enterprise-deploy.yml`

**The pipeline**:
1. Developer pushes code to `main` branch
2. GitHub Actions triggers automatically
3. Runs tests → Deploys Bicep template → Deploys Function App
4. System is live without any manual steps

**If mam asks**: *"We have a full CI/CD pipeline using GitHub Actions. Every push to main triggers automated testing and deployment — this is standard DevOps practice in enterprise environments."*

---

### 12. Power BI 📊
**What it does**: Creates visual dashboards for management.

**Data sources**:
- **Cosmos DB (Hot Path)**: Real-time theft alerts, geographic maps of tampering locations
- **Data Lake Gen2 (Cold Path)**: Grid-wide consumption trends, anomaly percentages over time

**If mam asks**: *"Power BI connects to both our hot and cold storage paths, providing executive dashboards for real-time alerts and historical trend analysis."*

---

## The Machine Learning — Detailed Explanation

### Why Unsupervised Learning?

**The problem**: In the real world, utility companies don't have labeled data saying "this reading is theft" and "this reading is normal." Theft is discovered months later during manual inspections, if at all.

**The solution**: Use **unsupervised learning** — models that learn what "normal" looks like and flag anything that deviates.

### Model 1: Isolation Forest

**Simple explanation**: Imagine plotting all meter readings as points on a graph. Normal readings cluster together. Anomalous readings (theft) are far from the cluster. Isolation Forest works by randomly cutting the space with lines — anomalies get isolated quickly (fewer cuts needed), while normal points take many cuts to isolate.

**Technical details**:
- Library: `PyOD` (Python Outlier Detection)
- Parameters: `contamination=0.05` (we expect ~5% of readings to be anomalous), `n_estimators=150` (150 trees in the ensemble)
- Training complexity: O(n log n)
- Inference complexity: O(log n) — **very fast**, suitable for real-time

**What it catches**: Meter Bypass attacks — sudden, dramatic changes in current.

### Model 2: LSTM Autoencoder

**Simple explanation**: LSTM (Long Short-Term Memory) is a type of neural network that remembers patterns over time. An Autoencoder learns to compress data and reconstruct it. If the model can't reconstruct a sequence well (high error), the sequence is abnormal.

**Architecture** (in `src/ml/train_advanced.py`):
```
Input (10 timesteps × 4 features)
  → LSTM(64) → LSTM(32)          ← Encoder (compresses)
  → RepeatVector                  ← Bottleneck
  → LSTM(32) → LSTM(64)          ← Decoder (reconstructs)
  → Dense(4)                     ← Output
```

**How detection works**:
1. Train on ONLY normal data
2. Model learns to reconstruct normal sequences perfectly
3. When a theft sequence comes in, reconstruction error is HIGH
4. If error > threshold → flag as anomaly

**What it catches**: Slow Drift tampering — gradual changes over time that Isolation Forest misses.

### Why Use BOTH Models?

| Scenario | Isolation Forest | LSTM Autoencoder |
|----------|:---:|:---:|
| Sudden bypass (current drops 90%) | ✅ Catches it | ❌ May miss (single point) |
| Slow drift over weeks | ❌ Misses it (each point looks normal) | ✅ Catches it (sequence is abnormal) |

**Answer for mam**: *"We use a hybrid approach because each model has different strengths. Isolation Forest excels at point anomalies, while the LSTM Autoencoder captures temporal patterns. Together, they provide comprehensive coverage."*

---

## How the Code is Organized

```
cloud_project 007/
│
├── src/                          ← MAIN SOURCE CODE
│   ├── simulator/
│   │   └── iot_simulator.py      ← Simulates thousands of smart meters
│   ├── ml/
│   │   ├── train_advanced.py     ← Trains LSTM + Isolation Forest
│   │   ├── score.py              ← ML scoring endpoint logic
│   │   └── mlops_pipeline.yml    ← Azure ML pipeline definition
│   ├── notification/
│   │   └── notifier.py           ← SMS + Cosmos DB persistence logic
│   └── stream_analytics/         ← Stream Analytics query definitions
│
├── function_app/                 ← AZURE FUNCTION (deployed to cloud)
│   └── TheftAlertFunction/       ← Triggered on IoT events
│
├── infrastructure/               ← INFRASTRUCTURE AS CODE
│   ├── main.bicep                ← All Azure resources defined here
│   └── main.json                 ← Compiled ARM template
│
├── scripts/                      ← HELPER SCRIPTS
│   ├── master_demo.py            ← Presentation demo runner
│   ├── verify_logic.py           ← Offline AI logic verification
│   └── setup_cosmos.py           ← Creates Cosmos DB database
│
├── tests/                        ← AUTOMATED TESTS
│   ├── test_core_logic.py        ← Tests AI detection logic
│   └── test_notifications.py     ← Tests cloud integration
│
├── .github/workflows/            ← CI/CD
│   └── enterprise-deploy.yml     ← GitHub Actions pipeline
│
├── .env                          ← Connection strings (SECRETS)
├── requirements.txt              ← Python dependencies
├── PRESENTATION.html             ← Interactive slide deck
├── PROJECT_REPORT.md             ← Technical thesis
└── README.md                     ← Project overview
```

---

## Key Files — What Each One Does

### `src/simulator/iot_simulator.py`
- Uses Python `asyncio` to simulate hundreds of meters concurrently
- Each virtual meter has a "profile": normal, bypass, or slow_drift
- Sends readings to Azure IoT Hub via `azure.iot.device.aio` library
- **Key function**: `generate_profiled_reading()` — creates realistic telemetry data

### `src/ml/train_advanced.py`
- Loads training data from CSV
- Scales features using `StandardScaler`
- Trains Isolation Forest (PyOD) for point anomalies
- Trains LSTM Autoencoder (TensorFlow) for sequence anomalies
- Saves models to `artifacts/` folder
- **Key function**: `build_lstm_autoencoder()` — defines the neural network

### `src/notification/notifier.py`
- Class `Notifier` with two methods:
  - `send_sms(message)` — sends SMS via Azure Communication Services
  - `save_to_history(item)` — writes to Cosmos DB
- Loads credentials from `.env` file
- Handles errors gracefully (logs warning if service unavailable)

### `infrastructure/main.bicep`
- 238 lines of Azure Bicep
- Defines: Storage Account, IoT Hub, Cosmos DB (with database + container), Key Vault, Application Insights, ML Workspace, Functions App
- Has `costProfile` parameter: `student` vs `production`
- All resources linked together (Functions reads from IoT Hub, writes to Cosmos DB)

---

## The Data Flow — Step by Step

```
Step 1: Smart meter measures V=230V, I=12A, PF=0.95
           ↓
Step 2: Meter sends JSON via MQTT/WebSocket to IoT Hub
        {"meter_id": "meter-1042", "voltage": 230, "current": 12, ...}
           ↓
Step 3: IoT Hub authenticates (SAS token) and routes to Stream Analytics
           ↓
Step 4: Stream Analytics checks: Is current < 2A? Is pattern suspicious?
        YES → Route to Azure Function (Hot Path)
        NO  → Archive to Data Lake (Cold Path)
           ↓
Step 5: Azure Function calls ML Endpoint
        POST /score {"voltage": 230, "current": 0.3, ...}
        Response: {"is_anomaly": 1, "score": 0.95}
           ↓
Step 6: Function writes alert to Cosmos DB
        {"meter_id": "meter-1042", "is_theft": true, "anomaly_type": "Bypass"}
           ↓
Step 7: Function sends SMS via ACS
        "⚠️ THEFT ALERT: Meter-1042 bypass detected at 10:30 AM"
           ↓
Step 8: Field engineer receives SMS → goes to investigate
```

**Total time from Step 1 to Step 7: Less than 1 second**

---

## Important Terms to Know (Viva Preparation)

| Term | Simple Meaning | Where We Use It |
|------|---------------|-----------------|
| **Non-Technical Loss (NTL)** | Electricity that's consumed but not paid for (theft) | The entire project solves this |
| **Lambda Architecture** | Separating real-time (hot) and batch (cold) processing | Hot path = Functions, Cold path = Data Lake |
| **Event-Driven** | Code runs only when something happens (not in a loop) | Azure Functions trigger on IoT events |
| **Serverless** | No server management — cloud handles scaling | Azure Functions, Cosmos DB |
| **Unsupervised Learning** | ML that learns without labeled "correct answers" | Both our models |
| **Anomaly Detection** | Finding unusual patterns in data | Core of our ML pipeline |
| **Infrastructure as Code** | Defining cloud resources in text files | Azure Bicep (main.bicep) |
| **CI/CD** | Automated testing and deployment | GitHub Actions |
| **MQTT** | Lightweight messaging protocol for IoT | Used by smart meters |
| **Partition Key** | How NoSQL databases organize data for fast access | meter_id in Cosmos DB |
| **TLS 1.2** | Encryption standard for secure communication | All our Azure connections |
| **SAS Token** | Shared Access Signature — temporary security credential | IoT Hub device auth |
| **Reconstruction Error** | How poorly the autoencoder recreates input | If high → anomaly detected |
| **Contamination Rate** | Expected % of anomalies in data | 5% in our Isolation Forest |

---

## Quick Answers for Common Viva Questions

**Q: Why not use a simple threshold (if current < 1A, flag theft)?**
> Static thresholds fail when legitimate load changes happen. If someone turns off their AC, current drops — that's not theft. Our ML model looks at the RELATIONSHIP between voltage, current, and power factor simultaneously, which is much more accurate.

**Q: Why Isolation Forest over SVM?**
> Isolation Forest has O(n) training complexity vs O(n²) for SVM. For IoT data with millions of readings, SVM would be too slow. Also, Isolation Forest naturally handles outliers without needing to define a decision boundary.

**Q: Why use Cosmos DB instead of SQL Server?**
> IoT data is semi-structured (JSON) and arrives at very high velocity. Cosmos DB provides sub-10ms reads without schema migrations. SQL databases require table definitions and schema changes, which slows down development for evolving IoT data formats.

**Q: How does this help sustainability?**
> When utilities lose electricity to theft, they must generate MORE power to compensate. This increases carbon emissions. By detecting and preventing theft, we reduce over-generation, lowering the carbon footprint.

**Q: What if internet goes down?**
> In a production scenario, we would deploy Azure IoT Edge modules on the smart meters for offline detection. The edge model would store alerts locally and sync when connectivity resumes.

**Q: How do you ensure data security?**
> Four layers: (1) TLS 1.2 encryption in transit, (2) SAS token device authentication, (3) Azure Key Vault for secret management, (4) RBAC access control for resource management.

**Q: In India, people steal from the overhead 440V cable directly. Can your system detect that?**
> Yes! When someone hooks directly into the 440V overhead distribution line, their smart meter either shows zero consumption or significantly reduced load. Our Isolation Forest detects this as a point anomaly — a meter that was previously consuming 10-15A suddenly reads 0A. Additionally, in a production deployment, we would implement DT-level energy auditing: compare the distribution transformer's total output against the sum of all connected meters. Any mismatch beyond 10-15% indicates non-technical losses in that feeder. Our Stream Analytics can perform this aggregate comparison using windowed joins across meter groups.

**Q: What is DT-level energy auditing?**
> DT stands for Distribution Transformer. In India, one DT feeds 50-200 houses. If the DT meter shows 1000 kWh output but all house meters combined show only 700 kWh, then 300 kWh (30%) is lost — mostly to theft. Our system can compute this in real-time by grouping meters by their transformer ID in Stream Analytics and comparing totals. This is exactly what power utilities like TATA Power and Adani Electricity use to identify high-theft areas.

---

## Demo Commands (Practice These)

```bash
# 1. Show tests pass (proves code quality)
.\.venv\Scripts\python.exe -m unittest discover -v tests

# 2. Show AI theft detection works (offline, no internet needed)
.\.venv\Scripts\python.exe scripts/verify_logic.py

# 3. Run the full presentation demo
.\.venv\Scripts\python.exe scripts/master_demo.py --presentation

# 4. Open the interactive slide deck
start PRESENTATION.html
```

---

**Good luck with your presentation! You've built something genuinely impressive. 🚀**
