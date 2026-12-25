import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

from core.models import AcademicActivity, ActivityType


class RemainingTimeTests(unittest.TestCase):
    @patch("core.models.datetime")
    def test_deadline_boundary_and_larger_intervals(self, clock):
        now = datetime(2026, 9, 1, 12)
        clock.now.return_value = now
        item = AcademicActivity("1", "c", "Math", ActivityType.QUIZ, "Quiz")
        for delta, expected in [
            (timedelta(milliseconds=-500), "⚠️ Overdue"),
            (timedelta(), "Due right now!"),
            (timedelta(minutes=45), "45 mins"),
            (timedelta(days=2, hours=3), "2 days 3 hrs"),
        ]:
            with self.subTest(delta=delta):
                item.deadline = now + delta
                self.assertEqual(item.remaining_str(), expected)
                self.assertEqual(item.is_overdue, delta < timedelta())
