"""Offline regression tests for final exam targets. Run with python -m unittest test_grade_boundaries."""
import unittest

from engine.gpa_engine import GPAEngine


class FinalExamTargetTests(unittest.TestCase):
    def test_normalized_grade_is_used_in_each_advice_path(self):
        for obtained, total, final, raw, expected, phrase in (
            (85, 90, 10, "  a-  ", "A-", "You already secured A-!"),
            (45, 60, 40, " b ", "B", "Need "),
            (10, 50, 50, "  a-  ", "A-", "Cannot reach A-."),
        ):
            with self.subTest(raw=raw, obtained=obtained):
                result = GPAEngine.calculate_marks_needed_in_final(obtained, total, final, raw)
                self.assertEqual(result["target_grade"], expected)
                self.assertIn(phrase, result["status_message"])
                self.assertNotIn(raw, result["status_message"])

    def test_unknown_or_blank_grade_is_not_secured(self):
        for grade in ("Z", "   "):
            with self.subTest(grade=grade):
                result = GPAEngine.calculate_marks_needed_in_final(21, 45, 30, grade)
                self.assertIsNone(result["target_percentage"])
                self.assertFalse(result["is_achievable"])
                self.assertFalse(result["already_secured"])
                self.assertIn("Invalid target grade", result["status_message"])

    def test_f_is_a_valid_zero_percent_target(self):
        result = GPAEngine.calculate_marks_needed_in_final(21, 45, 30, "F")
        self.assertEqual(result["target_percentage"], 0.0)
        self.assertTrue(result["is_achievable"])
        self.assertTrue(result["already_secured"])

    def test_grade_lookup_ignores_case_and_surrounding_spaces(self):
        result = GPAEngine.calculate_marks_needed_in_final(21, 45, 30, " b- ")
        self.assertEqual(result["target_percentage"], 68.0)
        self.assertEqual(result["marks_needed"], 30.0)


class FinalExamBoundaryTests(unittest.TestCase):
    def test_full_marks_can_reach_exact_cutoff(self):
        result = GPAEngine.calculate_marks_needed_in_final(21, 45, 30, "B-")
        self.assertEqual(result["max_reachable_grade"], "B-")
        self.assertEqual(result["marks_needed"], 30)
        self.assertTrue(result["is_achievable"])

    def test_exact_cutoff_is_already_secured(self):
        result = GPAEngine.calculate_marks_needed_in_final(51, 55, 20, "B-")
        self.assertTrue(result["already_secured"])
        self.assertEqual(result["marks_needed"], 0)

    def test_just_below_cutoff_still_requires_marks(self):
        result = GPAEngine.calculate_marks_needed_in_final(50.99, 55, 20, "B-")
        self.assertFalse(result["already_secured"])
        self.assertEqual(result["marks_needed"], 0.01)

    def test_short_by_a_hundredth_is_unreachable(self):
        result = GPAEngine.calculate_marks_needed_in_final(20.99, 45, 30, "B-")
        self.assertFalse(result["is_achievable"])
        self.assertEqual(result["marks_needed"], 30.01)

    def test_advice_preserves_exam_total_without_trailing_point_zero(self):
        for total, denominator in ((40.5, "40.5"), (40.0, "40")):
            with self.subTest(total=total):
                result = GPAEngine.calculate_marks_needed_in_final(42, 60, total, "B")
                self.assertEqual(result["final_exam_total"], total)
                self.assertIn(f"/{denominator} (", result["status_message"])


class ProjectionTests(unittest.TestCase):
    def test_projection_rejects_invalid_course_credits(self):
        for credits in (None, True, False, "3", 0, -1, float("nan"), float("inf")):
            with self.subTest(credits=credits), self.assertRaisesRegex(ValueError, "credits"):
                GPAEngine.project_cgpa(3, 90, [{"credits": credits, "expected_grade": "A"}])

    def test_projection_rejects_non_string_and_blank_grades(self):
        for grade in (None, 4, True, "", "   "):
            with self.subTest(grade=grade), self.assertRaisesRegex(ValueError, "expected grade"):
                GPAEngine.project_cgpa(3, 90, [{"credits": 3, "expected_grade": grade}])

    def test_projection_preserves_defaults_and_fractional_credits(self):
        result = GPAEngine.project_cgpa(3, 90, [{}, {"credits": 1.5, "expected_grade": "A"}])
        self.assertEqual(result["semester_credits"], 4.5)
        self.assertEqual(result["semester_gpa"], 3.33)

    def test_unknown_expected_grade_names_the_bad_value(self):
        with self.assertRaisesRegex(ValueError, "Z"):
            GPAEngine.project_cgpa(3, 90, [{"credits": 3, "expected_grade": "Z"}])

    def test_projection_accepts_zero_and_normalized_grades(self):
        for grade, points in [("F", 0.0), (" b+ ", 3.33)]:
            with self.subTest(grade=grade):
                result = GPAEngine.project_cgpa(3, 90, [{"credits": 3, "expected_grade": grade}])
                self.assertEqual(result["semester_gpa"], points)
