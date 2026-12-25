"""Offline regression tests for the sessional marks buffer."""
import unittest

from engine.margin_guard import CourseMarksEntry, MarginGuard


class MarginGuardTests(unittest.TestCase):
    @staticmethod
    def entry(obtained, total):
        return CourseMarksEntry(
            "test-course", "Test Course", "Midterm", obtained, total,
            "midterm", "2026-01-01",
        )

    def test_unreachable_a_is_critical(self):
        result = MarginGuard.compute_margin([self.entry(0, 20)])
        self.assertEqual(result["marks_needed_for_A"], 51)
        self.assertEqual(result["remaining_sessional"], 40)
        self.assertEqual(result["marks_buffer"], 0)
        self.assertEqual(result["alert_level"], "critical")
        self.assertIn("51.0", result["message"])
        self.assertIn("40", result["message"])

    def test_perfect_scores_leave_a_positive_buffer(self):
        result = MarginGuard.compute_margin([self.entry(50, 50)])
        self.assertEqual(result["marks_buffer"], 9)
        self.assertEqual(result["alert_level"], "warning")

    def test_lost_marks_reduce_the_buffer(self):
        for obtained, expected_buffer, expected_level in (
            (20, 9, "warning"),
            (18, 7, "warning"),
            (17, 6, "critical"),
            (11, 0, "critical"),
        ):
            with self.subTest(obtained=obtained):
                result = MarginGuard.compute_margin([self.entry(obtained, 20)])
                self.assertEqual(result["marks_buffer"], expected_buffer)
                self.assertEqual(result["alert_level"], expected_level)

    def test_large_positive_buffer_is_safe(self):
        result = MarginGuard.compute_margin(
            [self.entry(100, 100)], sessional_total=120, overall_total=200
        )
        self.assertEqual(result["marks_buffer"], 18)
        self.assertEqual(result["alert_level"], "safe")

    def test_empty_entries_keep_positive_safe_baseline(self):
        result = MarginGuard.compute_margin([])
        self.assertGreater(result["marks_buffer"], 0)
        self.assertEqual(result["alert_level"], "safe")


if __name__ == "__main__":
    unittest.main()
