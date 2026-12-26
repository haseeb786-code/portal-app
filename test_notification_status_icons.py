import unittest

from core.models import AcademicActivity, ActivityType, SubmissionStatus
from notifier.formatter import NotificationFormatter


class NotificationStatusIconsTests(unittest.TestCase):
    def test_status_icon_tracks_completion(self):
        expected_icons = {
            SubmissionStatus.NOT_SUBMITTED: "⚠️",
            SubmissionStatus.SUBMITTED: "✅",
            SubmissionStatus.LATE_SUBMITTED: "✅",
            SubmissionStatus.GRADED: "✅",
            SubmissionStatus.UNKNOWN: "⚠️",
        }

        for status in SubmissionStatus:
            with self.subTest(status=status):
                activity = AcademicActivity(
                    "fixture", "course", "Synthetic course",
                    ActivityType.ASSIGNMENT, "Synthetic task",
                    submission_status=status,
                )

                message = NotificationFormatter.format_new_activity(activity)
                expected = f"📋 *Status:* {expected_icons[status]} {status.value}"
                self.assertIn(expected, message.splitlines())
