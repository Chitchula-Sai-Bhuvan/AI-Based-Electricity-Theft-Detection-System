import json
import random
import os
import time
import logging
from datetime import datetime
from azure.iot.device import IoTHubDeviceClient
from azure.storage.blob import BlobServiceClient
from dotenv import load_dotenv

# Suppress noisy SDK background thread errors
logging.getLogger("azure.iot.device").setLevel(logging.ERROR)

# Load Environment
load_dotenv()
iot_conn = os.getenv("IOT_DEVICE_CONNECTION_STRING")
st_conn = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
device_id = "smart-meter-1"

def get_latest_blobs(blob_service_client):
    try:
        container_client = blob_service_client.get_container_client("scored-data")
        blobs = list(container_client.list_blobs())
        if not blobs:
            return []
        # Sort by name (which includes timestamp) descending
        sorted_blobs = sorted(blobs, key=lambda b: b.name, reverse=True)
        return [b.name for b in sorted_blobs[:3]]
    except Exception:
        return []

def run_unified():
    print("\n" + "="*60)
    print("--- UNIFIED IoT SIMULATOR & CLOUD MONITOR ---".center(60))
    print("="*60)
    
    if not iot_conn or not st_conn:
        print("ERROR: Missing connection strings in .env")
        return

    try:
        blob_service_client = BlobServiceClient.from_connection_string(st_conn)
        # Using Synchronous Client
        iot_client = IoTHubDeviceClient.create_from_connection_string(iot_conn, websockets=True)
        print("Connecting to IoT Hub...")
        iot_client.connect()
        print(f"SUCCESS: {device_id} is online and reflecting to Cloud.\n")
    except Exception as e:
        print(f"INITIALIZATION ERROR: {e}")
        return

    try:
        while True:
            # 1. GENERATE
            v = random.uniform(220, 240)
            i = random.uniform(5, 15)
            p = (v * i * 0.9) / 1000.0
            reading = {
                "meter_id": device_id,
                "timestamp": datetime.utcnow().isoformat(),
                "voltage": round(v, 2),
                "current": round(i, 2),
                "power_kwh": round(p, 3)
            }
            
            print(f"\n[DEVICE DATA] Generated values:")
            print(json.dumps(reading, indent=2))

            # 2. SEND TO IoT HUB
            iot_client.send_message(json.dumps(reading))
            print(f"[IOT HUB] Status: Sent (Entry Point Reflected)")

            # 3. SYNC TO BLOB (Cloud Storage)
            blob_name = f"scored-{device_id}-{int(time.time())}.json"
            blob_client = blob_service_client.get_blob_client(container="scored-data", blob=blob_name)
            data = {"telemetry": reading, "source": "unified-monitor-sync"}
            blob_client.upload_blob(json.dumps(data), overwrite=True)
            print(f"[STORAGE] Status: Uploaded (Cloud Storage Reflected)")

            # 4. MONITOR REFLECTION
            print(f"[REFLECTION] Verifying Live Cloud State...")
            latest = get_latest_blobs(blob_service_client)
            if latest:
                print(f"Latest records in Cloud Storage:")
                for b in latest:
                    print(f"  > {b}")
            else:
                print("  ! No records found in container yet.")

            print("-" * 60)
            time.sleep(5)
            
    except KeyboardInterrupt:
        print("\nMonitor stopped by user.")
    except Exception as e:
        print(f"\n[RUNTIME ERROR] {e}")
    finally:
        try:
            iot_client.disconnect()
            print("Disconnected from IoT Hub.")
        except:
            pass

if __name__ == "__main__":
    run_unified()
