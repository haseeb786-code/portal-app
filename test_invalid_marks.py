import unittest
from engine.gpa_engine import GPAEngine


class InvalidMarksTests(unittest.TestCase):
    def test_invalid_marks_return_clear_unachievable_results(self):
        for obtained, sessional, final in ((-1,50,50),(10,-20,60),(10,50,-1),(70,50,50)):
            with self.subTest(values=(obtained,sessional,final)):
                result = GPAEngine.calculate_marks_needed_in_final(obtained,sessional,final,"A")
                self.assertFalse(result["is_achievable"])
                self.assertFalse(result["already_secured"])
                self.assertIn("Invalid marks",result["status_message"])

    def test_valid_sessional_only_courses_still_work(self):
        secured = GPAEngine.calculate_marks_needed_in_final(40,40,0,"A")
        self.assertTrue(secured["already_secured"])
        self.assertTrue(secured["is_achievable"])
        short = GPAEngine.calculate_marks_needed_in_final(30,40,0,"A")
        self.assertFalse(short["is_achievable"])
        self.assertNotIn("Invalid",short["status_message"])
