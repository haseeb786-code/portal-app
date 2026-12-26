import unittest
from datetime import datetime, timedelta

from core.models import AcademicActivity, ActivityType, PriorityLevel, SubmissionStatus
from engine.priority import PriorityClassifier


class PriorityDeadlineChangeTests(unittest.TestCase):
    def test_earlier_deadline_only_escalates_unfinished_assignments(self):
        now = datetime.now()
        earlier_deadline = now + timedelta(days=5)
        changes = {"deadline": {"old": now + timedelta(days=6), "new": earlier_deadline}}

        for status, expected in (
            (SubmissionStatus.SUBMITTED, PriorityLevel.NORMAL),
            (SubmissionStatus.LATE_SUBMITTED, PriorityLevel.NORMAL),
            (SubmissionStatus.GRADED, PriorityLevel.NORMAL),
            (SubmissionStatus.NOT_SUBMITTED, PriorityLevel.CRITICAL),
            (SubmissionStatus.UNKNOWN, PriorityLevel.CRITICAL),
        ):
            with self.subTest(status=status):
                activity = AcademicActivity(
                    "a1", "c1", "History", ActivityType.ASSIGNMENT, "Reading",
                    deadline=earlier_deadline,
                    submission_status=status,
                )
                self.assertEqual(PriorityClassifier.classify(activity, changes), expected)

    def test_fyp_stays_critical_after_submission(self):
        now = datetime.now()
        earlier_deadline = now + timedelta(days=5)
        activity = AcademicActivity(
            "a1", "c1", "FYP", ActivityType.ASSIGNMENT, "Reading",
            deadline=earlier_deadline,
            submission_status=SubmissionStatus.SUBMITTED,
        )
        changes = {"deadline": {"old": now + timedelta(days=6), "new": earlier_deadline}}

        self.assertEqual(PriorityClassifier.classify(activity, changes), PriorityLevel.CRITICAL)

    def test_nearby_deadline_does_not_escalate_late_submission(self):
        activity = AcademicActivity(
            "a1", "c1", "History", ActivityType.ASSIGNMENT, "Reading",
            deadline=datetime.now() + timedelta(hours=12),
            submission_status=SubmissionStatus.LATE_SUBMITTED,
        )

        self.assertEqual(PriorityClassifier.classify(activity), PriorityLevel.HIGH)
