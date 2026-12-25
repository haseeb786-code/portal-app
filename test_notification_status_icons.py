import unittest
from core.models import AcademicActivity, ActivityType, SubmissionStatus
from notifier.formatter import NotificationFormatter


class NotificationStatusIconsTests(unittest.TestCase):
    def test_status_icon_tracks_completion(self):
        for status in SubmissionStatus:
            with self.subTest(status=status):
                activity = AcademicActivity("fixture","course","Synthetic course",ActivityType.ASSIGNMENT,
                                            "Synthetic task",submission_status=status)
                expected = "✅" if status in (SubmissionStatus.SUBMITTED,SubmissionStatus.GRADED) else "⚠️"
                self.assertIn(f"📋 *Status:* {expected} {status.value}",
                              NotificationFormatter.format_new_activity(activity))
