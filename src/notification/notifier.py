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
        self.sms_connection_string = os.getenv("ACS_CONNECTION_STRING", "")
        self.sms_from_number = os.getenv("ACS_FROM_PHONE_NUMBER", "")
        self.sms_to_number = os.getenv("ACS_TO_PHONE_NUMBER", "")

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

    def send_sms(self, message: str) -> bool:
        """Send an SMS alert when ACS is configured; otherwise fail gracefully."""
        if not self.sms_connection_string:
            logging.warning("SMS alerting not configured. Skipping notification.")
            return False

        if not self.sms_from_number or not self.sms_to_number:
            logging.warning("SMS phone numbers are not configured. Skipping notification.")
            return False

        try:
            from azure.communication.sms import SmsClient

            sms_client = SmsClient.from_connection_string(self.sms_connection_string)

            try:
                result = sms_client.send(
                    from_=self.sms_from_number,
                    to=self.sms_to_number,
                    message=message,
                )
            except TypeError:
                result = sms_client.send(
                    from_phone_number=self.sms_from_number,
                    to=self.sms_to_number,
                    message=message,
                )

            if hasattr(result, "successful"):
                return bool(getattr(result, "successful"))

            if isinstance(result, list):
                return all(getattr(item, "successful", False) for item in result)

            return True
        except Exception as e:
            logging.error(f"SMS send failed: {e}")
            return False

if __name__ == "__main__":
    # Quick local test
    n = Notifier()
    print("Notifier initialized (Cosmos Only Mode).")
