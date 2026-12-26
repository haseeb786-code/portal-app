"""Offline tests for non-positive reminders_sent values. Run with python -m unittest test_deadline_nonpositive_sent."""
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from core.database import Database
from core.models import AcademicActivity, ActivityType, Course, SubmissionStatus
from engine.deadline import DeadlineEngine


def evaluate(reminders_sent):
    with tempfile.TemporaryDirectory() as td:
        db = Database(str(Path(td) / "test.db"))
        db.upsert_course(Course(course_id="c1", name="CS"))
        db.upsert_activity(AcademicActivity(
            activity_id="dl1", course_id="c1", course_name="CS",
            activity_type=ActivityType.ASSIGNMENT, title="HW2",
            deadline=datetime.now() + timedelta(hours=10),
            submission_status=SubmissionStatus.NOT_SUBMITTED,
            reminders_sent=reminders_sent,
        ))
        return DeadlineEngine(db, reminder_hours=[24, 12, 6]).evaluate_reminders()


class NonpositiveSentTests(unittest.TestCase):
    def test_zero_sent_does_not_suppress_reminder(self):
        result = evaluate([0])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0][1], 12)

    def test_negative_sent_does_not_suppress_reminder(self):
        result = evaluate([-3])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0][1], 12)

    def test_positive_smaller_sent_still_deduplicates(self):
        self.assertEqual(evaluate([6]), [])


if __name__ == "__main__":
    unittest.main()