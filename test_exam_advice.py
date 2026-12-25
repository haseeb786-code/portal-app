import unittest

from engine.gpa_engine import GPAEngine


class ExamAdviceTests(unittest.TestCase):
    def test_positive_deficits_do_not_display_as_zero(self):
        for score, shown in [(56.96, "0.04"), (56.999, "0.001"), (27.6, "29.4"), (27, "30.0")]:
            with self.subTest(score=score):
                result = GPAEngine.calculate_marks_needed_in_final(score, 60, 40, "C-")
                self.assertFalse(result["already_secured"])
                self.assertIn(f"Need {shown}/40 ", result["status_message"])
