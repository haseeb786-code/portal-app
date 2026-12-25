import unittest
from engine.gpa_engine import GPAEngine


class ProjectionInputsTests(unittest.TestCase):
    def test_invalid_inputs_raise_value_error(self):
        for cgpa, completed, credits in ((3,-3,3),(-0.1,3,3),(4.1,3,3),(3,3,0),(3,3,-1)):
            with self.subTest(values=(cgpa,completed,credits)):
                with self.assertRaises(ValueError):
                    GPAEngine.project_cgpa(cgpa,completed,[{"credits":credits,"expected_grade":"A"}])

    def test_first_semester_uses_semester_grade_without_division_by_zero(self):
        result = GPAEngine.project_cgpa(0,0,[{"credits":3,"expected_grade":"B"}])
        self.assertEqual(result["semester_gpa"],3.0)
        self.assertEqual(result["projected_cgpa"],3.0)

    def test_empty_semester_keeps_current_cgpa(self):
        self.assertEqual(GPAEngine.project_cgpa(3.2,12,[])["projected_cgpa"],3.2)
