"""Read-only API contract checks against the local application state."""

import unittest

from app import app


class ApiContractTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_system_info_exposes_actual_asset_presence(self):
        response = self.client.get("/api/system-info")
        self.assertEqual(response.status_code, 200)
        info = response.get_json()
        self.assertIsInstance(info["yolo_model_present"], bool)
        self.assertIsInstance(info["training_dataset_config_present"], bool)
        self.assertIsInstance(info["training_script_present"], bool)

    def test_analytics_and_assistant_status_contracts(self):
        summary = self.client.get("/api/analytics/summary")
        self.assertEqual(summary.status_code, 200)
        self.assertIn("statistics", summary.get_json())
        assistant = self.client.get("/api/analytics/assistant/status")
        self.assertEqual(assistant.status_code, 200)
        self.assertIsInstance(assistant.get_json()["configured"], bool)


if __name__ == "__main__":
    unittest.main()
