import unittest
import json
from datetime import datetime
import os
import sys

# Add src to path
sys.path.append(os.path.join(os.getcwd(), 'src'))

from simulator.iot_simulator import generate_profiled_reading

def detect_anomaly(reading):
    """Local heuristic helper for testing that mimics cloud fallback logic."""
    if reading.get('current', 10) < 5.0 and reading.get('voltage', 200) > 220:
        return 1
    return 0

class TestCoreLogic(unittest.TestCase):

    def test_telemetry_generation(self):
        """Verify that telemetry contains all required fields and reasonable values."""
        reading = generate_profiled_reading("test-meter", "normal", 0)
        
        self.assertEqual(reading["meter_id"], "test-meter")
        self.assertIn("timestamp", reading)
        self.assertGreater(reading["voltage"], 200)
        self.assertGreater(reading["current"], 0)
        self.assertGreater(reading["power_kwh"], 0)
        self.assertTrue(0.85 <= reading["pf"] <= 1.0)

    def test_theft_simulation_logic(self):
        """Verify that 'bypass' profile correctly modifies values."""
        # In 'bypass' profile, at step 16 reading should be an anomaly
        reading = generate_profiled_reading("test-meter", "bypass", 16)
        
        self.assertTrue(reading["is_theft"])
        self.assertEqual(reading["anomaly_type"], "Meter Bypass")
        self.assertLess(reading["current"], 2.0)

    def test_heuristic_anomaly_detection(self):
        """Verify the local heuristic detection logic."""
        # Normal reading
        normal = {"voltage": 230, "current": 12.0}
        self.assertEqual(detect_anomaly(normal), 0)
        
        # Suspicious reading (Low current with high voltage)
        very_low = {"voltage": 230, "current": 0.5}
        self.assertEqual(detect_anomaly(very_low), 1)

    def test_json_payload_integrity(self):
        """Ensure the generated reading remains valid JSON."""
        reading = generate_profiled_reading("meter-123", "normal", 1)
        payload = json.dumps(reading)
        reloaded = json.loads(payload)
        self.assertEqual(reloaded["meter_id"], "meter-123")

if __name__ == "__main__":
    unittest.main()

