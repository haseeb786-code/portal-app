"""Offline regression tests for Telegram margin alert sanitization."""
import unittest

from engine.margin_guard import MarginGuard


class MarginTelegramAlertTests(unittest.TestCase):
    def test_safe_returns_none(self):
        margin = {
            "alert_level": "safe",
            "obtained_total": 55,
            "possible_total": 60,
            "current_pct": 91.7,
            "marks_buffer": 9.0,
            "message": "SAFE: all good",
        }
        self.assertIsNone(MarginGuard.build_telegram_alert("SE [Section A]", margin))

    def test_strips_backticks_and_brackets(self):
        margin = {
            "alert_level": "critical",
            "obtained_total": 5,
            "possible_total": 20,
            "current_pct": 25.0,
            "marks_buffer": 0.0,
            "message": "Check `code` [section_1]",
        }

        alert = MarginGuard.build_telegram_alert("SE [Section A]", margin)

        self.assertIsNotNone(alert)
        self.assertIn("SE Section A", alert)
        self.assertIn("Check code section 1", alert)
        self.assertNotIn("`", alert)
        self.assertNotIn("[", alert)
        self.assertNotIn("]", alert)
        self.assertIn("_Check code section 1_", alert)


if __name__ == "__main__":
    unittest.main()
