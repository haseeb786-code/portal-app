"""Offline regression tests for non-string grade lookups. Run with python -m unittest test_gpa_grade_lookup_none."""
import unittest

from engine.gpa_engine import GPAEngine


class NonStringGradeLookupTests(unittest.TestCase):
    def test_none_grade_returns_none(self):
        self.assertIsNone(GPAEngine.grade_point_to_min_percentage(None))

    def test_other_non_string_grades_return_none(self):
        for bad in (85, 4.0, ["A"], {"grade": "A"}):
            with self.subTest(bad=bad):
                self.assertIsNone(GPAEngine.grade_point_to_min_percentage(bad))

    def test_valid_grades_still_resolve(self):
        self.assertEqual(GPAEngine.grade_point_to_min_percentage("A"), 85.0)
        self.assertEqual(GPAEngine.grade_point_to_min_percentage(" b+ "), 75.0)
        self.assertIsNone(GPAEngine.grade_point_to_min_percentage("Z"))

    def test_marks_needed_with_none_target_does_not_crash(self):
        result = GPAEngine.calculate_marks_needed_in_final(21, 45, 30, None)
        self.assertIsNone(result["target_percentage"])
        self.assertFalse(result["is_achievable"])
        self.assertIn("Invalid target grade", result["status_message"])


if __name__ == "__main__":
    unittest.main()
