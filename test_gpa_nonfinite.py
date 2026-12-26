import math
import unittest

from engine.gpa_engine import GPAEngine


class NonfiniteFinalMarksTests(unittest.TestCase):
    def test_nonfinite_values_return_finite_invalid_result(self):
        for position in range(3):
            for value in (float("nan"), float("inf"), float("-inf")):
                with self.subTest(position=position, value=value):
                    args = [40.0, 50.0, 50.0]
                    args[position] = value
                    result = GPAEngine.calculate_marks_needed_in_final(*args, "A")
                    self.assertFalse(result["is_achievable"])
                    self.assertIn("Invalid marks", result["status_message"])
                    for key in ("current_sessional", "sessional_total", "final_exam_total",
                                "marks_needed", "percentage_needed_in_final", "max_reachable_percentage"):
                        self.assertTrue(math.isfinite(result[key]), key)
                    self.assertEqual(result[("current_sessional", "sessional_total", "final_exam_total")[position]], 0.0)

    def test_valid_input_still_calculates(self):
        result = GPAEngine.calculate_marks_needed_in_final(40, 50, 50, "A")
        self.assertTrue(result["is_achievable"])
        self.assertEqual(result["marks_needed"], 45.0)
