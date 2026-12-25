import unittest

from engine.gpa_engine import GPAEngine


class PassingTargetTests(unittest.TestCase):
    def test_all_passing_grades_in_descending_order(self):
        results = GPAEngine.simulate_all_targets_for_course(20, 60, 40)
        self.assertEqual(
            [row["target_grade"] for row in results],
            ["A", "A-", "B+", "B", "B-", "C+", "C", "C-", "D+", "D"],
        )
