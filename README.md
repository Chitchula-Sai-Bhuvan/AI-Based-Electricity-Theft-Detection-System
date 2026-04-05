# Enterprise Grid-OS: AI-Powered Electricity Theft Detection System

**An End-to-End Cloud-Native IoT Framework for Real-Time Non-Technical Loss Detection**

[![Azure](https://img.shields.io/badge/Cloud-Microsoft%20Azure-0078D4?logo=microsoftazure)](https://portal.azure.com)
[![Python](https://img.shields.io/badge/Runtime-Python%203.10+-3776AB?logo=python)](https://python.org)
[![TensorFlow](https://img.shields.io/badge/ML-TensorFlow%20+%20Isolation%20Forest-FF6F00?logo=tensorflow)](https://tensorflow.org)
[![Status](https://img.shields.io/badge/Build-v4.2%20Enterprise%20Ready-brightgreen)]()

---

## 📋 Table of Contents

1. [Problem Statement](#1-problem-statement)
2. [System Architecture](#2-system-architecture)
3. [Core Components](#3-core-components)
4. [Machine Learning Pipeline](#4-machine-learning-pipeline)
5. [Project Structure](#5-project-structure)
6. [Deployment Guide](#6-deployment-guide)
7. [Running the Simulator](#7-running-the-simulator)
8. [Testing & Verification](#8-testing--verification)
9. [Future Scope](#9-future-scope)

---

## 1. Problem Statement

Global electricity theft causes estimated losses of **$96 billion annually** (World Bank, 2022). Traditional detection methods rely on periodic manual meter inspections, which are slow, expensive, and easily circumvented. This project presents an **AI-driven, cloud-native solution** that performs real-time anomaly detection on smart meter telemetry streams, enabling utility companies to detect and respond to theft within seconds rather than months.

---

## 2. System Architecture

The system follows a **Lambda Architecture** pattern with separate Hot Path (real-time alerting) and Cold Path (batch analytics) pipelines:

```mermaid
flowchart TD
    subgraph Edge["🏠 Edge Layer"]
        Meters["Smart Meters<br/>(Thousands)"]
    end

    subgraph Ingestion["☁️ Azure Ingestion"]
        IOT["Azure IoT Hub<br/>(MQTT/WebSockets)"]
        ASA["Azure Stream Analytics"]
    end

    subgraph HotPath["🔴 Hot Path (Real-Time)"]
        FUNC["Azure Functions<br/>(Async Python)"]
        AML["Azure ML Endpoint<br/>(Isolation Forest + LSTM)"]
        COSMOS["Cosmos DB<br/>(Alerts Audit Log)"]
        ACS["Communication Services<br/>(SMS Alerts)"]
    end

    subgraph ColdPath["🔵 Cold Path (Batch)"]
        ADLS["Data Lake Gen2<br/>(Raw Telemetry)"]
        PBI["Power BI<br/>(Analytics Dashboard)"]
    end

    Meters -->|"TLS 1.2 Encrypted"| IOT
    IOT --> ASA
    ASA -->|"Suspicious Events"| FUNC
    ASA -->|"Raw Archiving"| ADLS
    FUNC <-->|"REST Scoring"| AML
    FUNC -->|"Confirmed Anomaly"| COSMOS
    FUNC -->|"Instant Alert"| ACS
    ADLS --> PBI
    COSMOS --> PBI
```

---

## 3. Core Components

| # | Component | Azure Service | Purpose |
|---|-----------|---------------|---------|
| 1 | **Device Ingestion** | IoT Hub (S1) | Secure bi-directional communication with smart meters via MQTT/WebSockets |
| 2 | **Stream Processing** | Stream Analytics | Real-time windowed aggregation and routing of telemetry events |
| 3 | **Cold Storage** | Data Lake Gen2 | Hierarchical storage for historical analysis and ML retraining |
| 4 | **ML Inference** | Azure ML Managed Endpoint | Hosts the trained Isolation Forest + LSTM Autoencoder hybrid model |
| 5 | **Serverless Orchestration** | Azure Functions (Python) | Event-driven scoring pipeline with async HTTP execution |
| 6 | **Alert Persistence** | Cosmos DB (NoSQL) | Globally distributed, sub-10ms audit log for theft alerts |
| 7 | **Notifications** | Communication Services | Automated SMS dispatch to field engineers |
| 8 | **Visualization** | Power BI | Executive dashboards for grid-wide consumption metrics |

---

## 4. Machine Learning Pipeline

### 4.1 Dual-Model Hybrid Architecture

The system employs two complementary models:

| Model | Type | Strength | Use Case |
|-------|------|----------|----------|
| **Isolation Forest** | Tree-based Unsupervised | Fast inference, O(n) complexity | Real-time point anomaly detection |
| **LSTM Autoencoder** | Deep Learning Sequential | Temporal pattern recognition | Slow drift and resistance tampering |

### 4.2 Why Unsupervised Learning?

Real-world electricity theft data is **inherently unlabeled** — utilities rarely know exactly when theft occurs. Our unsupervised approach learns "normal" consumption patterns and flags deviations, eliminating the need for costly labeled training data.

### 4.3 Detection Profiles

| Profile | Signature | Detection Method |
|---------|-----------|-----------------|
| **Meter Bypass** | Sudden 90-99% current drop, stable voltage | Isolation Forest (point anomaly) |
| **Slow Drift** | Gradual voltage degradation + current decline | LSTM Autoencoder (sequence anomaly) |
| **Normal** | V: 225-235V, I: 10-15A, PF: 0.90-0.99 | Baseline reference |

### 4.4 MLOps Continuous Retraining

The training pipeline is defined declaratively in `src/ml/mlops_pipeline.yml` and can be triggered as new baseline data arrives in the Data Lake:

```bash
az ml job create --file src/ml/mlops_pipeline.yml \
  --workspace-name mlw-grid-xxxx \
  --resource-group rg-enterprise-v2
```

---

## 5. Project Structure

```
cloud_project 007/
├── .github/workflows/         # CI/CD pipeline (GitHub Actions)
│   └── enterprise-deploy.yml  # Automated Azure deployment
├── infrastructure/            # Infrastructure-as-Code
│   ├── main.bicep             # Azure Bicep template (all resources)
│   └── main.json              # Compiled ARM template
├── src/
│   ├── simulator/             # IoT telemetry simulator
│   │   └── iot_simulator.py   # Async multi-meter simulation engine
│   ├── ml/                    # Machine Learning
│   │   ├── train_advanced.py  # LSTM + Isolation Forest hybrid trainer
│   │   ├── score.py           # Inference endpoint logic
│   │   └── mlops_pipeline.yml # Azure ML pipeline definition
│   ├── notification/          # Alerting subsystem
│   │   └── notifier.py        # SMS + Cosmos DB persistence
│   └── stream_analytics/      # ASA query definitions
├── function_app/              # Azure Functions (Hot Path)
│   └── TheftAlertFunction/    # Event-driven scoring function
├── scripts/                   # Operational scripts
│   ├── master_demo.py         # Presentation-ready demo runner
│   ├── verify_logic.py        # Offline logic verification
│   └── setup_cosmos.py        # Database provisioning
├── tests/                     # Automated test suite
│   ├── test_core_logic.py     # AI detection logic tests
│   └── test_notifications.py  # Cloud integration tests
├── data/                      # Training datasets
├── artifacts/                 # Trained model artifacts
├── powerbi/                   # Power BI data preparation
└── requirements.txt           # Python dependencies
```

---

## 6. Deployment Guide

### 6.1 Infrastructure (Azure Bicep)

```bash
# Login to Azure
az login

# Create Resource Group
az group create --name rg-enterprise-v2 --location eastus

# Deploy all resources (IoT Hub, Cosmos DB, Functions, ML, etc.)
az deployment group create \
  --resource-group rg-enterprise-v2 \
  --template-file infrastructure/main.bicep \
  --parameters costProfile=student
```

### 6.2 Local Environment

```bash
python -m venv .venv
.\.venv\Scripts\activate        # Windows
pip install -r requirements.txt

# Configure credentials
copy .env.example .env
# Edit .env with your Azure connection strings
```

---

## 7. Running the Simulator

The async simulator emulates hundreds of concurrent smart meters pushing telemetry to Azure IoT Hub:

```bash
# Run with 500 virtual meters at 1-second intervals
python src/simulator/iot_simulator.py --num-meters 500 --interval 1.0
```

For offline verification (no cloud required):
```bash
python scripts/verify_logic.py
```

---

## 8. Testing & Verification

```bash
# Run full test suite
python -m unittest discover -v tests

# Expected output: 5 passed, 1 skipped (SMS requires phone provisioning)
```

| Test | Description | Status |
|------|-------------|--------|
| `test_generate_normal_reading` | Normal load simulation accuracy | ✅ Pass |
| `test_heuristic_anomaly_detection` | Bypass theft detection fires correctly | ✅ Pass |
| `test_slow_drift_detection` | Drift tampering detection fires correctly | ✅ Pass |
| `test_data_format_compliance` | JSON schema validation | ✅ Pass |
| `test_cosmos_persistence_logic` | Cloud database write verification | ✅ Pass |
| `test_sms_alert_logic` | SMS notification dispatch | ⏭️ Skip |

---

## 9. Future Scope

1. **Federated Learning**: Train models across distributed utility networks without sharing raw data
2. **Digital Twin Integration**: Azure Digital Twins for real-time grid topology modeling
3. **Edge AI Deployment**: Push lightweight models to IoT Edge devices for offline detection
4. **Blockchain Audit Trail**: Immutable tamper-proof records for legal proceedings

---

**Build Version**: v4.2 (Enterprise Ready)
**Cloud Region**: Azure East Asia
**Submission Date**: April 2026
**Institution**: Amrita Vishwa Vidyapeetham
