import argparse
import json
import random
import asyncio
from datetime import datetime, timedelta
from azure.iot.device.aio import IoTHubDeviceClient
from dotenv import load_dotenv
import os
import sys
import logging

# Ensure project 'src' is in path for imports
sys.path.append(os.path.join(os.getcwd(), 'src'))

# Suppress noisy SDK background thread errors
logging.getLogger("azure.iot.device").setLevel(logging.ERROR)

def generate_profiled_reading(device_id: str, profile_type: str, step: int) -> dict:
    """Generates a reading based on a specific load/anomaly profile."""
    # Base load (Normal)
    v = random.uniform(225.0, 235.0)
    i = random.uniform(10.0, 15.0)
    pf = random.uniform(0.90, 0.99)
    
    # Apply profile modifiers
    is_anomaly = False
    anomaly_type = "None"
    
    if profile_type == "bypass":
        # Sudden massive drop in current (meter bypass)
        if step % 20 > 15: # Anomaly triggers in a cyclical window 
            i *= random.uniform(0.01, 0.1) # 90-99% drop
            is_anomaly = True
            anomaly_type = "Meter Bypass"
            
    elif profile_type == "slow_drift":
        # Resistance tempering causing slow voltage drift and current drop
        degradation = (step % 50) / 50.0 # builds up over 50 steps
        if degradation > 0.7:
            v -= (50 * degradation)
            i *= (1.0 - degradation)
            is_anomaly = True
            anomaly_type = "Slow Drift/Tampering"

    p = (v * i * pf) / 1000.0

    return {
        "meter_id": device_id, 
        "timestamp": (datetime.utcnow() + timedelta(hours=5, minutes=30)).isoformat(),
        "voltage": round(v, 2), 
        "current": round(i, 2), 
        "power_kwh": round(p, 3), 
        "pf": round(pf, 3),
        "is_theft": is_anomaly,
        "anomaly_type": anomaly_type
    }

async def simulate_meter(client: IoTHubDeviceClient, device_id: str, profile: str, interval: float):
    """Simulates a single meter's lifecycle continuously."""
    step = 0
    print(f"[+] Started virtual meter task: {device_id} [{profile}]")
    
    while True:
        try:
            reading = generate_profiled_reading(device_id, profile, step)
            message = json.dumps(reading)
            
            # Asynchronously send message
            await client.send_message(message)
            
            if reading["is_theft"]:
                print(f"[\033[91m!\033[0m] THEFT DETECTED: {device_id} | Type: {reading['anomaly_type']} | V:{reading['voltage']} I:{reading['current']}")
            else:
                if step % 10 == 0: # Print heartbeat every 10th step to reduce spam
                    print(f"[\033[92mOK\033[0m] {device_id} | V:{reading['voltage']} I:{reading['current']}")

            step += 1
            await asyncio.sleep(interval)
            
        except asyncio.CancelledError:
            print(f"[-] Stopping virtual meter task: {device_id}")
            break
        except Exception as e:
            print(f"[\033[93mWARN\033[0m] {device_id} send failed: {str(e)[:50]}...")
            await asyncio.sleep(5)

async def main():
    parser = argparse.ArgumentParser(description="Enterprise Grid-OS Telemetry Simulator")
    parser.add_argument("--interval", type=float, default=2.0, help="Seconds between telemetry messages per meter")
    parser.add_argument("--num-meters", type=int, default=5, help="Number of virtual meters to simulate concurrently")
    args = parser.parse_args()
    
    load_dotenv()
    iot_conn = os.getenv("IOT_DEVICE_CONNECTION_STRING")
    
    if not iot_conn:
        print("[\033[91mFATAL\033[0m] IOT_DEVICE_CONNECTION_STRING not found in .env")
        sys.exit(1)

    print("\033[96m" + "="*50)
    print(" 🚀 ENTERPRISE SMART GRID SIMULATOR INITIALIZING ")
    print("="*50 + "\033[0m")
    print(f"Targeting: {iot_conn.split(';')[0]}")
    print(f"Virtual Meters: {args.num_meters} | Interval: {args.interval}s")
    
    # For simulation purposes hitting a single IoT Hub Device Connection endpoint, 
    # we use one client but spoof the `meter_id` in the JSON payload representing thousands of devices.
    # In a true production provisioning scenario, we would use Device Provisioning Service (DPS).
    client = IoTHubDeviceClient.create_from_connection_string(iot_conn, websockets=True)
    
    print("[*] Connecting to Azure IoT Hub...")
    try:
        await client.connect()
        print("[\033[92mSUCCESS\033[0m] Connected to IoT Hub.")
    except Exception as e:
        print(f"[\033[91mFATAL\033[0m] Failed to connect: {e}")
        sys.exit(1)

    profiles = ["normal", "normal", "bypass", "slow_drift"]
    tasks = []
    
    for i in range(args.num_meters):
        meter_id = f"enterprise-meter-{i+1000}"
        # Assign a random profile to each meter, biased heavily towards normal behavior
        profile = random.choices(profiles, weights=[45, 45, 5, 5])[0]
        tasks.append(asyncio.create_task(simulate_meter(client, meter_id, profile, args.interval)))

    try:
        await asyncio.gather(*tasks)
    except KeyboardInterrupt:
        print("\n[*] Graceful shutdown initiated...")
    finally:
        for t in tasks: t.cancel()
        await client.disconnect()
        print("[*] Disconnected from IoT Hub. Exit.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass

