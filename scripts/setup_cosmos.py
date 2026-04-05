"""Setup Cosmos DB database and container for Grid-OS."""
import os
import sys
import traceback
from dotenv import load_dotenv

load_dotenv()

conn = os.getenv("COSMOS_CONNECTION_STRING", "")
if not conn or "Placeholder" in conn:
    print("[FAIL] COSMOS_CONNECTION_STRING not set in .env")
    sys.exit(1)

try:
    from azure.cosmos import CosmosClient, PartitionKey
except ImportError:
    print("[FAIL] azure-cosmos not installed. Run: pip install azure-cosmos")
    sys.exit(1)

DB_NAME = os.getenv("COSMOS_DATABASE_NAME", "TheftDetectionDB")
CONTAINER_NAME = os.getenv("COSMOS_CONTAINER_NAME", "TelemetryHistory")

print(f"[*] Connecting to Cosmos DB...")
try:
    client = CosmosClient.from_connection_string(conn)
    print("[OK] Connected to Cosmos DB.")
except Exception as e:
    print(f"[FAIL] Could not connect: {e}")
    traceback.print_exc()
    sys.exit(1)

print(f"[*] Creating database '{DB_NAME}'...")
try:
    db = client.create_database_if_not_exists(id=DB_NAME)
    print(f"[OK] Database '{DB_NAME}' ready.")
except Exception as e:
    print(f"[FAIL] Database creation failed: {e}")
    traceback.print_exc()
    sys.exit(1)

print(f"[*] Creating container '{CONTAINER_NAME}'...")
try:
    container = db.create_container_if_not_exists(
        id=CONTAINER_NAME,
        partition_key=PartitionKey(path="/meter_id"),
        offer_throughput=400
    )
    print(f"[OK] Container '{CONTAINER_NAME}' ready.")
except Exception as e:
    print(f"[FAIL] Container creation failed: {e}")
    traceback.print_exc()
    sys.exit(1)

# Quick test write
print("[*] Writing test document...")
try:
    test_item = {
        "id": "setup-verification-001",
        "meter_id": "test-meter-setup",
        "timestamp": "2026-04-03T00:00:00",
        "voltage": 230.0,
        "current": 12.5,
        "is_theft": False,
        "anomaly_type": "None"
    }
    container.upsert_item(test_item)
    print("[OK] Test document written successfully!")
    print("\n===== COSMOS DB SETUP COMPLETE =====")
except Exception as e:
    print(f"[FAIL] Test write failed: {e}")
    traceback.print_exc()
    sys.exit(1)
