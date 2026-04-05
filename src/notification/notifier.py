import os
import logging
from azure.cosmos import CosmosClient
from dotenv import load_dotenv

# Load for local testing
load_dotenv()

class Notifier:
    def __init__(self):
        # Cosmos Config
        self.cosmos_connection = os.getenv("COSMOS_CONNECTION_STRING", "")
        self.db_name = os.getenv("COSMOS_DATABASE_NAME", "TheftDetectionDB")
        self.container_name = os.getenv("COSMOS_CONTAINER_NAME", "TelemetryHistory")

        self.cosmos_client = None

        if self.cosmos_connection:
            try:
                self.cosmos_client = CosmosClient.from_connection_string(self.cosmos_connection)
            except Exception as e:
                logging.error(f"Failed to initialize Cosmos Client: {e}")

    def save_to_history(self, item: dict) -> bool:
        """Saves telemetry item to Cosmos DB for historical tracking."""
        client = self.cosmos_client
        if client is None:
            logging.warning("Cosmos DB not configured. Skipping persistence.")
            return False
        
        try:
            db = client.get_database_client(self.db_name)
            container = db.get_container_client(self.container_name)
            
            # Ensure ID field exists for Cosmos DB
            if 'id' not in item:
                # Use a combination of meter_id and timestamp for uniqueness
                meter_id = item.get('meter_id', 'unknown')
                timestamp = item.get('timestamp', 'now').replace(':', '-').replace('.', '-')
                item['id'] = f"{meter_id}-{timestamp}"
                
            container.upsert_item(item)
            logging.info(f"Item {item['id']} saved to Cosmos DB history.")
            return True
        except Exception as e:
            logging.error(f"Cosmos DB save failed for item {item.get('id')}: {e}")
            return False

if __name__ == "__main__":
    # Quick local test
    n = Notifier()
    print("Notifier initialized (Cosmos Only Mode).")
