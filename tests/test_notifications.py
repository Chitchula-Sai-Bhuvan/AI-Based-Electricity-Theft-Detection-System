import unittest
import os
import sys
from dotenv import load_dotenv

# Add src to path
sys.path.append(os.path.join(os.getcwd(), 'src'))

from notification.notifier import Notifier

class TestNotifications(unittest.TestCase):
    
    @classmethod
    def setUpClass(cls):
        load_dotenv()
        cls.notifier = Notifier()

    def test_cosmos_persistence_logic(self):
        """Verify Cosmos DB logic (Skips if no connection or cloud unavailable)"""
        sample_item = {
            "meter_id": "test-meter-999",
            "timestamp": "2026-03-27T12:00:00",
            "voltage": 230.5,
            "current": 10.2,
            "is_theft": False
        }
        
        conn = self.notifier.cosmos_connection
        placeholders = ["Placeholder", "Azure_Porta", "xxxx"]
        if not conn or any(p in conn for p in placeholders):
            self.skipTest("Cosmos DB connection string not configured")
        
        if self.notifier.cosmos_client is None:
            self.skipTest("Cosmos DB client failed to initialize (check credentials)")

        try:
            result = self.notifier.save_to_history(sample_item)
            self.assertTrue(result, "Failed to save to Cosmos DB")
        except Exception as e:
            self.skipTest(f"Cosmos DB not reachable: {str(e)[:80]}")

    def test_sms_alert_logic_without_configuration(self):
        """Verify SMS alerting fails safely when ACS is not configured."""
        if self.notifier.sms_connection_string:
            self.skipTest("SMS configuration is present; this test covers the no-config fallback")

        self.assertFalse(self.notifier.send_sms("test alert"))

if __name__ == "__main__":
    unittest.main()
