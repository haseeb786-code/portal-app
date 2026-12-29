import unittest

from demo import run_demo


class OfflineDemoTests(unittest.TestCase):
    def test_demo_runs_offline_and_produces_core_outputs(self):
        report = run_demo()
        self.assertEqual(report["courses"], 3)
        self.assertEqual(report["activities"], 3)
        self.assertGreaterEqual(report["critical_count"], 1)
        self.assertTrue(report["due_reminders"])
        self.assertEqual(report["final_target"]["target_grade"], "A")
        self.assertGreater(report["cgpa_projection"]["projected_cgpa"], 3.20)
        self.assertIn(report["margin"]["alert_level"], ("safe", "warning", "critical"))
        self.assertTrue(any("75%" in tip for tip in report["advising"]))
        self.assertIn("DAILY ACADEMIC SUMMARY", report["summary"])


if __name__ == "__main__":
    unittest.main()
