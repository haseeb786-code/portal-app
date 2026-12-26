import unittest

from engine.gpa_engine import GPAEngine


class ProjectCGPAInputTests(unittest.TestCase):
    def test_rejects_non_finite_and_invalid_inputs(self):
        courses = [{"course_name": "CS", "credits": 3, "expected_grade": "A"}]
        for value in (True, False, float("nan"), float("inf"), -1, "3"):
            with self.subTest(completed_credits=value), self.assertRaises(ValueError):
                GPAEngine.project_cgpa(3.0, value, courses)
        for value in (True, False, float("nan"), float("inf"), -1, 4.1, "3"):
            with self.subTest(current_cgpa=value), self.assertRaises(ValueError):
                GPAEngine.project_cgpa(value, 3, courses)

    def test_valid_inputs_still_project(self):
        result = GPAEngine.project_cgpa(3.0, 0, [{"credits": 3, "expected_grade": "A"}])
        self.assertEqual(result["projected_cgpa"], 4.0)
