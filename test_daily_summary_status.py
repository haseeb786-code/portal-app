import unittest
from unittest.mock import patch
from core.models import AcademicActivity, ActivityType
from notifier.formatter import NotificationFormatter


class DailySummaryStatusTests(unittest.TestCase):
    def test_only_positive_durations_get_left_suffix(self):
        activity = AcademicActivity("fixture","course","Synthetic course",ActivityType.ASSIGNMENT,"Task")
        for remaining, expected in (("2 hrs","2 hrs left"),("⚠️ Overdue","⚠️ Overdue"),
                                     ("Due right now!","Due right now!"),
                                     ("No deadline specified","No deadline specified")):
            with self.subTest(remaining=remaining), patch.object(activity,"remaining_str",return_value=remaining):
                report = NotificationFormatter.format_daily_summary([], [activity], [], [], "http://127.0.0.1")
                self.assertIn(f"Task ({expected})",report)
                if remaining != "2 hrs":
                    self.assertNotIn(remaining+" left",report)
