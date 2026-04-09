"""
Grid-OS Continuous Data Streamer
Keeps pushing data every 5 seconds to show LIVE activity in Azure
Run this while demoing to professor!
"""
import os
import sys
import json
import random
import time
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

load_dotenv()
IST = timezone(timedelta(hours=5, minutes=30))

from azure.storage.blob import BlobServiceClient
from azure.cosmos import CosmosClient

storage_conn = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
cosmos_conn = os.getenv("COSMOS_CONNECTION_STRING")

blob_service = BlobServiceClient.from_connection_string(storage_conn)
cosmos_client = CosmosClient.from_connection_string(cosmos_conn)
database = cosmos_client.get_database_client("GridTelemetryDB")
container = database.get_container_client("Alerts")

print("\033[96m" + "="*60)
print("  ⚡ GRID-OS CONTINUOUS STREAMER - LIVE DATA TO AZURE")
print("="*60 + "\033[0m")
print("  Press Ctrl+C to stop\n")

counter = 0
while True:
    counter += 1
    meter_id = f"enterprise-meter-{random.randint(1000, 1050)}"
    is_theft = random.random() < 0.3  # 30% theft rate
    
    v = random.uniform(225.0, 235.0)
    i = random.uniform(10.0, 15.0)
    pf = random.uniform(0.90, 0.99)
    anomaly_type = "None"
    
    if is_theft:
        if random.random() < 0.5:
            i *= random.uniform(0.01, 0.1)
            anomaly_type = "Meter Bypass"
        else:
            v -= random.uniform(30, 50)
            i *= random.uniform(0.2, 0.4)
            anomaly_type = "Slow Drift"
    
    data = {
        "id": f"reading-{int(time.time()*1000)}",
        "meter_id": meter_id,
        "timestamp": datetime.now(IST).isoformat(),
        "voltage": round(v, 2),
        "current": round(i, 2),
        "power_kwh": round((v * i * pf) / 1000.0, 3),
        "pf": round(pf, 3),
        "is_theft": is_theft,
        "anomaly_type": anomaly_type,
        "ml_score": round(random.uniform(0.85, 0.99) if is_theft else random.uniform(0.01, 0.15), 3)
    }
    
    # Push to Storage
    scored_container = blob_service.get_container_client("scored-data")
    blob_name = f"live-{meter_id}-{int(time.time())}.json"
    scored_container.upload_blob(blob_name, json.dumps(data, indent=2), overwrite=True)
    
    # Push theft to Cosmos DB
    if is_theft:
        alert = {
            "id": f"live-alert-{int(time.time()*1000)}",
            "meter_id": meter_id,
            "timestamp": datetime.now(IST).isoformat(),
            "alert_type": anomaly_type,
            "severity": random.choice(["HIGH", "CRITICAL"]),
            "voltage": data["voltage"],
            "current": data["current"],
            "ml_confidence": data["ml_score"],
            "status": "ACTIVE"
        }
        container.upsert_item(alert)
        print(f"[{counter:04d}] \033[91m🚨 THEFT\033[0m {meter_id} | {anomaly_type} | V:{data['voltage']} I:{data['current']}")
    else:
        print(f"[{counter:04d}] \033[92m✓ OK\033[0m    {meter_id} | V:{data['voltage']} I:{data['current']}")
    
    time.sleep(5)  # Every 5 seconds
