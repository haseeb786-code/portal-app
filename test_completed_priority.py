import unittest
from datetime import datetime, timedelta

from core.models import AcademicActivity, ActivityType, PriorityLevel, SubmissionStatus
from engine.priority import PriorityClassifier


class CompletedPriorityTests(unittest.TestCase):
    def test_distant_completed_assignment_keeps_normal_priority(self):
        item = AcademicActivity(
            "1", "c", "Math", ActivityType.ASSIGNMENT, "Reading",
            submission_status=SubmissionStatus.SUBMITTED,
            deadline=datetime.now() + timedelta(days=5),
        )
        self.assertEqual(PriorityClassifier.classify(item), PriorityLevel.NORMAL)

    def test_deadline_escalation_only_for_unfinished_work(self):
        for kind, title in [(ActivityType.QUIZ, "Quiz"), (ActivityType.ASSIGNMENT, "Urgent")]:
            for status, expected in [
                (SubmissionStatus.NOT_SUBMITTED, PriorityLevel.CRITICAL),
                (SubmissionStatus.SUBMITTED, PriorityLevel.HIGH),
                (SubmissionStatus.GRADED, PriorityLevel.HIGH),
            ]:
                with self.subTest(kind=kind, status=status):
                    item = AcademicActivity(
                        "1", "c", "Math", kind, title, submission_status=status,
                        deadline=datetime.now() + timedelta(hours=12),
                    )
                    self.assertEqual(PriorityClassifier.classify(item), expected)
                    item.course_name = "FYP"
                    self.assertEqual(PriorityClassifier.classify(item), PriorityLevel.CRITICAL)
