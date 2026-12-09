import sys
import unittest
from pathlib import Path

HOST = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HOST))
import lab_mode
import security_analysis


class LabModeTests(unittest.TestCase):
    def test_scenarios_are_explicitly_synthetic_and_explain_limits(self):
        for key in lab_mode.SCENARIOS:
            report = lab_mode.run_scenario(key)
            self.assertEqual(report["classification"], "DEMO/SYNTHETIC")
            self.assertTrue(all(event["source"] == "DEMO/SYNTHETIC" for event in report["events"]))
            self.assertTrue(report["limitations"])

    def test_management_examples_are_simulated_only(self):
        report = lab_mode.run_scenario("management-events")
        self.assertEqual({event["event"] for event in report["events"]}, {"deauthentication", "beacon_observation_burst"})
        self.assertIn("não expõe", report["defensive_interpretation"])

    def test_inventory_analysis_uses_nonconclusive_indicators(self):
        result = security_analysis.analyze_access_points([
            {"ssid": "DEMO-NET", "bssid": "02:00:00:00:00:01", "rssi_dbm": -48},
            {"ssid": "DEMO-NET", "bssid": "02:00:00:00:00:02", "rssi_dbm": -72},
        ])
        indicator = result["indicators"][0]
        self.assertEqual(indicator["distinct_bssids"], 2)
        self.assertIn("Pode ser", indicator["interpretation"])
        self.assertEqual(result["rssi_summary_dbm"]["minimum"], -72)


if __name__ == "__main__":
    unittest.main()
