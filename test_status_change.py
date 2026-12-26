import unittest

from core.models import AcademicActivity, ActivityType, SubmissionStatus
from notifier.formatter import NotificationFormatter


class StatusChangeTests(unittest.TestCase):
    def setUp(self):
        self.activity = AcademicActivity("a1", "c1", "SE", ActivityType.ASSIGNMENT, "HW 1")

    def test_confirmed_transitions_show_actual_status(self):
        for previous, current in (
            (SubmissionStatus.NOT_SUBMITTED, SubmissionStatus.SUBMITTED),
            (SubmissionStatus.NOT_SUBMITTED, SubmissionStatus.LATE_SUBMITTED),
            (SubmissionStatus.SUBMITTED, SubmissionStatus.GRADED),
        ):
            with self.subTest(status=current.value):
                message = NotificationFormatter.format_status_change(
                    self.activity, previous.value, current.value
                )
                self.assertIn("Submission Confirmed", message)
                self.assertIn(f"*Status:* {current.value}", message)
                self.assertNotIn("Please verify", message)

    def test_return_to_not_submitted_still_warns(self):
        message = NotificationFormatter.format_status_change(
            self.activity, SubmissionStatus.SUBMITTED.value, SubmissionStatus.NOT_SUBMITTED.value
        )
        self.assertIn("Submission Status Alert", message)
        self.assertIn("Not Submitted (Previously: Submitted)", message)
        self.assertIn("Please verify", message)
        self.assertNotIn("Submission Confirmed", message)
