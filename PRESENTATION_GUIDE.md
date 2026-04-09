# 🎤 Project Presentation Guide: Grid-OS

This document serves as your cheat sheet for explaining the **AI-Based Electricity Theft Detection System** to your supervisor ("mam").

## 1. High-Level Architecture
The system follows an **Event-Driven Architecture** where data flows from the physical meter to the cloud for real-time analysis.

```mermaid
graph TD
    A[Smart Meter Simulator] -- "MQTT/WebSocket" --> B[Azure IoT Hub]
    B -- "Event Trigger" --> C[Azure Function / Logic Engine]
    C -- "Scoring Request" --> D[Azure ML Endpoint]
    D -- "Anomaly Score" --> C
    C -- "Persistence" --> E[Azure Cosmos DB]
    C -- "If Theft Detected" --> F[Azure Communication Services]
    F -- "SMS Alert" --> G[Utility Company Mobile]
    E -- "Visualization" --> H[Power BI / Dashboard]
```

---

## 2. Key Services & How to Explain Them

| Service | Real Name | How to Explain to "Mam" |
| :--- | :--- | :--- |
| **Ingestion** | **Azure IoT Hub** | "This is our **Secure Gateway**. It handles thousands of meters simultaneously using the MQTT protocol, ensuring every heartbeat of data is encrypted and authenticated." |
| **Intelligence** | **Azure ML (AML)** | "This is the **Brain** of the system. It hosts our **Isolation Forest model** which uses unsupervised learning to detect 'point anomalies' (like a sudden meter bypass) in milliseconds." |
| **Persistence** | **Azure Cosmos DB** | "This is our **Speed-Scale Database**. Unlike traditional SQL, Cosmos DB allows us to store millions of telemetry records with sub-10ms latency, giving us a complete historical audit trail of consumption." |
| **Alerting** | **Azure Communication Services** | "This is our **Automated Responder**. Instead of just logging an error, the system proactively sends a **Direct SMS Alert** to the area engineer's phone the moment theft is confirmed." |
| **Storage** | **Azure Blob Storage** | "This is our **Data Lake**. It stores the raw historical logs for long-term auditing and future model retraining (the 'Cold Path' of our architecture)." |

---

## 3. The "Deep Technical" Edge (The Viva "Winner")

When she asks **"How is your AI better than simple rules?"**, use these points:

1.  **Hybrid Detection**: "We don't just use one model. We use **Isolation Forest** for sudden attacks (Meter Bypass) and **LSTM Autoencoders** for slow, gradual tampering (Slow Drift). Rules can't catch a thief who slowly reduces their consumption over months, but our LSTM can."
2.  **Unsupervised Advantage**: "Real-world utility data is rarely labeled (we don't know who is a thief until we catch them). Our system is **unsupervised**, meaning it learns what 'normal' looks like and identifies anything else as a threat automatically."
3.  **End-to-End Latency**: "The entire process—from the theft occurring to the SMS landing on a phone—happens in **less than 2 seconds**. This transforms the utility's response from reactive to proactive."

---

## 4. Operational Status (Mental Check)
- **Status**: Everything is **✅ Operational**.
- **Region**: All resources are deployed in **Azure East Asia** (Hong Kong) for optimal performance.
- **Security**: The system uses **SAS (Shared Access Signature)** tokens and **TLS 1.2** for all communications.

---

> [!TIP]
> **Pro-Tip**: If you have the dashboard open, show her the **Real-Time Telemetry Graph**. Point out how the **Anomaly Score** spikes when you simulate a "Meter Bypass" in your script.
