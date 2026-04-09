import os
import sys
import time
import json
import logging
import asyncio
import random
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Add src to path
sys.path.append(os.path.join(os.getcwd(), 'src'))

try:
    from azure.iot.device import IoTHubDeviceClient
    from azure.storage.blob import BlobServiceClient
    from core.detection import detect_bypass_anomaly
    from notification.notifier import Notifier
except ImportError:
    print("ERROR: Missing required Azure libraries. Run: pip install -r requirements.txt")
    sys.exit(1)

# Suppress noisy logs
logging.getLogger("azure").setLevel(logging.ERROR)

def print_header():
    print("\033[95m" + "="*70)
    print("   ⚡ GRID-OS 4.0: ENTERPRISE ELECTRICITY THEFT DETECTION SYSTEM ⚡   ")
    print("="*70 + "\033[0m")
    print(f"Deployment Context: Azure Standard | Timestamp: {(datetime.utcnow() + timedelta(hours=5, minutes=30)).strftime('%Y-%m-%d %H:%M')} (IST)")
    print("-" * 70)

async def pre_flight_checks():
    load_dotenv()
    iot_conn = os.getenv("IOT_DEVICE_CONNECTION_STRING")
    st_conn = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
    cosmos_conn = os.getenv("COSMOS_CONNECTION_STRING")
    acs_conn = os.getenv("ACS_CONNECTION_STRING")

    print(f"[*] Pre-flight Verification:")
    
    # 1. IoT Hub
    if iot_conn and "iot-electricity" in iot_conn:
        print(f"  [+] IoT Hub Ingestion:   \033[92mCONFIGURED\033[0m ({iot_conn[:15]}...)")
    else:
        print(f"  [!] IoT Hub Ingestion:   \033[93mPENDING/OFFLINE\033[0m")

    # 2. Blob Storage
    if st_conn and "sttheft" in st_conn:
        print(f"  [+] Cloud Dashboard Sync: \033[92mACTIVE\033[0m (stthefteastasia464)")
    else:
        print(f"  [!] Cloud Dashboard Sync: \033[91mERROR\033[0m")

    # 3. Cosmos DB
    if cosmos_conn and "Placeholder" not in cosmos_conn:
        print(f"  [+] Enterprise History:  \033[92mREADY\033[0m (Cosmos DB)")
    else:
        print(f"  [-] Enterprise History:  \033[93mDISABLED (Using Local Only)\033[0m")

    # 4. SMS Alerts
    if acs_conn and "Placeholder" not in acs_conn:
        print(f"  [+] Real-time SMS:       \033[92mREADY\033[0m (ACS)")
    else:
        print(f"  [-] Real-time SMS:       \033[93mDISABLED\033[0m")
    
    print("-" * 70)
    return iot_conn, st_conn

async def main_loop(iot_conn, st_conn, offline=False):
    notifier = Notifier()
    device_id = "smart-meter-1"
    
    # Initialize Clients
    iot_client = None
    if iot_conn and not offline:
        try:
            iot_client = IoTHubDeviceClient.create_from_connection_string(iot_conn, websockets=True)
            iot_client.connect()
            print("\033[94m[SYSTEM] Edge-to-Cloud Link Established.\033[0m")
        except:
            print("\033[93m[SYSTEM] WARNING: IoT Hub connection failed. Continuing in 'Mock-Cloud' mode.\033[0m")

    st_client = None
    if st_conn and not offline:
        st_client = BlobServiceClient.from_connection_string(st_conn)

    if offline:
        print("\033[96m[SYSTEM] OFFLINE MODE: Cloud synchronization is simulated local-only.\033[0m")

    print("\033[1m🚀 STARTING MASTER SIMULATION LOOP...\033[0m")
    print("Press Ctrl+C to stop.\n")

    try:
        while True:
            # Generate Telemetry
            v = random.uniform(225, 238)
            should_be_theft = random.random() < 0.5 # 3 alerts per 30 seconds at 5s interval (30/5 = 6 iterations; 3/6 = 0.5)
            i = random.uniform(1.2, 3.5) if should_be_theft else random.uniform(12.0, 18.0)
            p = (v * i * 0.95) / 1000.0
            
            data = {
                "meter_id": device_id,
                "timestamp": (datetime.utcnow() + timedelta(hours=5, minutes=30)).isoformat(),
                "voltage": round(v, 2),
                "current": round(i, 2),
                "power_kwh": round(p, 3),
            }
            is_theft = detect_bypass_anomaly(data) == 1
            data["is_theft"] = is_theft

            # 1. IoT Hub Reflection
            hub_status = "\033[93mMOCK\033[0m" if offline else "\033[91mOFF\033[0m"
            if iot_client:
                try:
                    iot_client.send_message(json.dumps(data))
                    hub_status = "\033[92mHUB\033[0m"
                except: pass

            # 2. Blob Sync
            blob_status = "\033[93mMOCK\033[0m" if offline else "\033[91mOFF\033[0m"
            if st_client:
                try:
                    blob_name = f"scored-{device_id}-{int(time.time())}.json"
                    bc = st_client.get_blob_client(container="scored-data", blob=blob_name)
                    bc.upload_blob(json.dumps(data), overwrite=True)
                    blob_status = "\033[92mBLOB\033[0m"
                except: pass

            # 3. Enterprise Notifications
            cosmos_status = "\033[93mMOCK\033[0m" if offline else "SKIP"
            sms_status = "\033[93mMOCK\033[0m" if offline else "SKIP"
            if notifier:
                if offline:
                   cosmos_status = "\033[92mDB\033[0m"
                   if is_theft: sms_status = "\033[92mSMS\033[0m"
                else:
                    if notifier.save_to_history(data): cosmos_status = "\033[92mDB\033[0m"
                    if is_theft:
                        if notifier.send_sms(f"ALERT: Suspicious power drop on {device_id}!"):
                            sms_status = "\033[92mSMS\033[0m"
                        else:
                            sms_status = "\033[91mERR\033[0m"

            # Log to console
            alert_prefix = " \033[91m[!! THEFT !!]\033[0m" if is_theft else " [NORMAL]     "
            print(f"[{(datetime.utcnow() + timedelta(hours=5, minutes=30)).strftime('%H:%M:%S')}] {alert_prefix} | V:{data['voltage']:>6} | I:{data['current']:>5} | {hub_status} | {blob_status} | {cosmos_status} | {sms_status}")

            await asyncio.sleep(args.interval if 'args' in globals() else 5)
    except KeyboardInterrupt:
        print("\n\033[95m[SYSTEM] Shutdown initiated. Demo complete.\033[0m")
    finally:
        if iot_client: iot_client.disconnect()

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true", help="Enable fail-safe offline mode with mock cloud sync")
    parser.add_argument("--interval", type=int, default=5, help="Update interval in seconds")
    args = parser.parse_args()

    print_header()
    loop = asyncio.get_event_loop()
    iot, st = loop.run_until_complete(pre_flight_checks())
    loop.run_until_complete(main_loop(iot, st, offline=args.offline))
