"""Offline tests for non-string grade lookup. Run with python -m unittest test_gpa_grade_lookup_none."""
import unittest

from engine.gpa_engine import GPAEngine


class GradeLookupNoneTests(unittest.TestCase):
    def test_none_grade_returns_none(self):
        self.assertIsNone(GPAEngine.grade_point_to_min_percentage(None))

    def test_int_grade_returns_none(self):
        self.assertIsNone(GPAEngine.grade_point_to_min_percentage(85))

    def test_normal_grade_still_works(self):
        self.assertEqual(GPAEngine.grade_point_to_min_percentage("A"), 85.0)

    def test_marks_needed_with_none_target(self):
        result = GPAEngine.calculate_marks_needed_in_final(21, 45, 30, target_letter=None)
        self.assertIsNone(result["target_percentage"])
        self.assertFalse(result["is_achievable"])
        self.assertIn("Invalid target grade", result["status_message"])


if __name__ == "__main__":
    unittest.main()