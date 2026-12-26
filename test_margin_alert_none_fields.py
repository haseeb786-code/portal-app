import unittest

from engine.margin_guard import MarginGuard


class MarginAlertTests(unittest.TestCase):
    def test_missing_text_and_safe_alert(self):
        margin = {"alert_level": "warning", "obtained_total": 10, "possible_total": 15,
                  "current_pct": 66.7, "marks_buffer": 4.0, "message": None}
        alert = MarginGuard.build_telegram_alert(None, margin)
        self.assertIn("MARGIN ALERT — Course", alert)
        self.assertNotIn("None", alert)
        self.assertIsNone(MarginGuard.build_telegram_alert(None, {"alert_level": "safe"}))

    def test_markdown_sanitization_remains(self):
        margin = {"alert_level": "critical", "obtained_total": 1, "possible_total": 2,
                  "current_pct": 50.0, "marks_buffer": 1, "message": "[bad]*_`"}
        alert = MarginGuard.build_telegram_alert("[CS]*_`", margin)
        self.assertIn("MARGIN ALERT — CS ", alert)
        self.assertIn("_bad _", alert)
