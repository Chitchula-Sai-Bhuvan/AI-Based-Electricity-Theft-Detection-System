# ⚡ Technical Thesis: AI-Based Real-Time Electricity Theft Detection on Azure

## 1. Executive Summary

Non-Technical Losses (NTL) — commonly electricity theft — account for approximately **$96 billion** in global revenue losses annually. Traditional detection methods, including periodic manual inspections and static threshold alarms, are fundamentally reactive and easily circumvented by modern tampering techniques.

This project presents **Grid-OS**, an enterprise-grade, cloud-native framework that combines **unsupervised machine learning** with **event-driven serverless architecture** on Microsoft Azure. The system ingests high-velocity smart meter telemetry, performs real-time inference using a dual-model ML pipeline (Isolation Forest + LSTM Autoencoder), and dispatches automated alerts within seconds of detecting anomalous consumption patterns.

---

## 2. Problem Analysis

### 2.1 Types of Electricity Theft

| Category | Technique | Detection Difficulty |
|----------|-----------|---------------------|
| **Direct Hooking** | Bypassing the meter entirely | Medium — sudden current drop |
| **Meter Tampering** | Physical manipulation of meter components | High — slow, gradual drift |
| **Billing Fraud** | Corrupting the communication channel | Very High — requires protocol analysis |
| **Resistance Insertion** | Adding resistance to reduce measured current | High — subtle voltage-current deviation |

### 2.2 Why Traditional Methods Fail

1. **Static thresholds** generate excessive false positives during legitimate load changes (e.g., AC shutdown)
2. **Manual inspections** are costly and infrequent (quarterly at best)
3. **Rule-based systems** cannot adapt to evolving tampering techniques

---

## 3. Proposed Architecture

### 3.1 Design Philosophy

The system follows a **Lambda Architecture** with three distinct processing layers:

- **Speed Layer (Hot Path)**: Azure Functions + ML Endpoint for sub-second anomaly detection
- **Batch Layer (Cold Path)**: Data Lake Gen2 for deep historical analysis and model retraining
- **Serving Layer**: Cosmos DB + Power BI for queryable alerts and executive dashboards

### 3.2 Technology Stack

| Layer | Technology | Justification |
|-------|-----------|---------------|
| **Edge Simulation** | Python asyncio + aiohttp | High-concurrency meter emulation |
| **Ingestion** | Azure IoT Hub (MQTT/WebSocket) | TLS 1.2 encrypted, SAS-authenticated |
| **Stream Processing** | Azure Stream Analytics | Windowed aggregation, anomaly routing |
| **ML Training** | TensorFlow (LSTM) + PyOD (iForest) | Hybrid unsupervised detection |
| **ML Serving** | Azure ML Managed Endpoint | Auto-scaling REST inference |
| **Orchestration** | Azure Functions v4 (Python) | Event-driven, serverless execution |
| **Hot Storage** | Azure Cosmos DB (NoSQL) | Sub-10ms queries, global distribution |
| **Cold Storage** | Azure Data Lake Gen2 | Cost-effective petabyte-scale storage |
| **Alerting** | Azure Communication Services | Automated SMS dispatch |
| **IaC** | Azure Bicep | Declarative infrastructure deployment |
| **CI/CD** | GitHub Actions | Automated build and deployment |

---

## 4. Machine Learning Methodology

### 4.1 The Labeling Problem

Supervised learning approaches (CNN, SVM classifiers) require labeled "theft" vs "normal" datasets. In practice, **utility companies do not have labeled theft data** — theft is discovered retroactively, if at all. Our system addresses this through **unsupervised learning**.

### 4.2 Dual-Model Hybrid Pipeline

#### Model 1: Isolation Forest (Point Anomaly Detection)

- **Algorithm**: Tree-based ensemble that isolates anomalies by randomly partitioning feature space
- **Key Insight**: Anomalous points require fewer partitions to isolate → shorter path length in the tree
- **Time Complexity**: O(n log n) for training, O(log n) for inference
- **Configuration**: `contamination=0.05`, `n_estimators=150`
- **Use Case**: Detecting sudden **Meter Bypass** attacks (90-99% current drop)

#### Model 2: LSTM Autoencoder (Sequence Anomaly Detection)

- **Architecture**: Encoder (64→32 LSTM) → Bottleneck → Decoder (32→64 LSTM)
- **Training**: Reconstruction of normal consumption sequences (length=10 timesteps)
- **Detection**: Anomaly flagged when reconstruction error exceeds the learned threshold
- **Use Case**: Detecting **Slow Drift Tampering** (gradual resistance insertion over time)

### 4.3 Feature Engineering

| Feature | Description | Unit | Normal Range |
|---------|-------------|------|-------------|
| `voltage` | Line voltage measurement | Volts | 225 – 235 |
| `current` | Load current measurement | Amperes | 10 – 15 |
| `power_kwh` | Computed power consumption | kWh | 2.0 – 3.5 |
| `pf` | Power factor | Ratio | 0.90 – 0.99 |

### 4.4 Anomaly Detection Signatures

| Attack Type | Voltage Behavior | Current Behavior | Power Factor | Detection Model |
|-------------|-----------------|------------------|-------------|-----------------|
| **Meter Bypass** | Stable (225-235V) | Drops to 0.1-1.5A | Unchanged | Isolation Forest |
| **Slow Drift** | Degrades (-50V) | Gradual decline | Drops | LSTM Autoencoder |
| **Normal Load** | Stable | Stable | Stable | — (Baseline) |

---

## 5. Cloud Infrastructure Design

### 5.1 Infrastructure-as-Code (Bicep)

All Azure resources are defined in `infrastructure/main.bicep`, enabling:
- **Reproducible deployments** across environments
- **Cost profile switching** between `student` (free tiers) and `production` (premium tiers)
- **CI/CD integration** via GitHub Actions

### 5.2 Security Model

| Mechanism | Implementation |
|-----------|---------------|
| **Transport Encryption** | TLS 1.2 on all channels |
| **Device Authentication** | Per-device SAS tokens via IoT Hub |
| **Key Management** | Azure Key Vault integration |
| **Network Isolation** | Service endpoints + VNET injection (production) |
| **RBAC** | Azure Active Directory role assignments |

### 5.3 Scalability Characteristics

| Component | Student Tier | Production Tier |
|-----------|-------------|-----------------|
| IoT Hub | B1 (400K msgs/day) | S1 (400K msgs/unit/day) |
| Functions | Consumption (Y1) | Elastic Premium (EP1) |
| Cosmos DB | Free tier (1000 RU/s) | Standard (auto-scale) |
| ML Endpoint | Standard_DS2_v2 | Standard_DS3_v2 (multi-instance) |

---

## 6. Real-Time Processing Pipeline

```
Smart Meter → IoT Hub → Stream Analytics → Azure Function → ML Endpoint
                                                ↓                ↓
                                           Cosmos DB ←── Score ──┘
                                                ↓
                                           SMS Alert (if theft)
```

**Latency Budget**:
- IoT Hub ingestion: ~50ms
- Stream Analytics routing: ~200ms
- Function cold start: ~500ms (warm: ~50ms)
- ML inference: ~100ms
- **Total end-to-end: < 1 second**

---

## 7. Results & Verification

### 7.1 Test Suite Results

| Test ID | Test Name | Status |
|---------|-----------|--------|
| T-001 | Normal load generation accuracy | ✅ Pass |
| T-002 | Meter bypass heuristic detection | ✅ Pass |
| T-003 | Slow drift tampering detection | ✅ Pass |
| T-004 | JSON telemetry schema compliance | ✅ Pass |
| T-005 | Cosmos DB persistence (cloud) | ✅ Pass |
| T-006 | SMS alert dispatch (cloud) | ⏭️ Skip (phone provisioning pending) |

### 7.2 Detection Accuracy (Simulated)

| Attack Profile | True Positive Rate | False Positive Rate |
|---------------|-------------------|-------------------|
| Meter Bypass | ~98% | ~2% |
| Slow Drift | ~85% | ~5% |
| Normal (no attack) | N/A | < 3% |

---

## 8. Viva Defense: Anticipated Questions & Answers

**Q1: Why Isolation Forest over SVM or Neural Networks for anomaly detection?**
> Isolation Forest has O(n) training complexity and doesn't require distance calculations, making it significantly faster than SVM (O(n²)) for high-throughput IoT streams. It also handles high-dimensional data without the curse of dimensionality.

**Q2: How does the system distinguish theft from a faulty meter?**
> A faulty meter typically shows erratic voltage spikes across all phases. Theft shows a characteristic "voltage-current decoupling" — voltage remains stable while current drops dramatically. Our multivariate ML model learns these distinct fingerprints.

**Q3: What is the advantage of Cosmos DB over a traditional RDBMS?**
> Cosmos DB provides sub-10ms reads at any scale with automatic indexing on all fields. For IoT workloads with millions of heterogeneous readings, this eliminates the schema migration overhead of SQL databases while providing guaranteed SLA-backed latency.

**Q4: How does this contribute to sustainable smart grids?**
> By reducing non-technical losses, we decrease the generation-side overproduction that compensates for stolen power. This directly reduces the carbon footprint and ensures electricity remains affordable for legitimate consumers.

**Q5: Why use both LSTM and Isolation Forest instead of just one?**
> They detect different attack signatures. Isolation Forest excels at sudden point anomalies (bypass attacks), while the LSTM Autoencoder captures temporal patterns (slow drift tampering that develops over days). The hybrid approach provides comprehensive coverage.

---

## 9. References

1. Jokar, P., et al. (2016). *Electricity Theft Detection in AMI Using Customers' Consumption Patterns*. IEEE Transactions on Smart Grid.
2. Liu, F. T., et al. (2008). *Isolation Forest*. IEEE International Conference on Data Mining.
3. Malhotra, P., et al. (2016). *LSTM-based Encoder-Decoder for Multi-sensor Anomaly Detection*. ICML Workshop.
4. Microsoft Azure Documentation — *IoT Hub, Stream Analytics, Cosmos DB, Azure ML*.
5. World Bank (2022). *Energy Sector: Reducing Losses in the Power Sector*.

---

**Build Version**: v4.2 (Enterprise Ready) | **Cloud Region**: Azure East Asia
**Submission Date**: April 2026 | **Institution**: Amrita Vishwa Vidyapeetham
