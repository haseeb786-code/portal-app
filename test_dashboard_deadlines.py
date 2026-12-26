"""Exercise dashboard counts with real SQLite rows and a fixed local clock."""
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from core.database import Database
from core.models import AcademicActivity, ActivityType, Course, SubmissionStatus


class DashboardDeadlineTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.db = Database(str(Path(directory.name) / "test.db"))
        self.db.upsert_course(Course(course_id="c", name="Example"))
        self.now = datetime(2026, 12, 31, 14, 0)

    def add_task(self, name, deadline, status=SubmissionStatus.NOT_SUBMITTED):
        self.db.upsert_activity(AcademicActivity(
            activity_id=name, course_id="c", course_name="Example",
            activity_type=ActivityType.ASSIGNMENT, title=name,
            deadline=deadline, submission_status=status,
        ))

    def counts(self):
        with patch("core.database.datetime") as clock:
            clock.now.return_value = self.now
            result = self.db.get_dashboard_summary()
        return (result["pending_assignments"], result["upcoming_24h"], result["overdue_count"])

    def test_late_submissions_are_done_regardless_of_deadline(self):
        self.add_task("late", self.now - timedelta(hours=1), SubmissionStatus.LATE_SUBMITTED)
        self.add_task("updated deadline", self.now + timedelta(hours=2), SubmissionStatus.LATE_SUBMITTED)
        self.assertEqual(self.counts(), (0, 0, 0))
        self.assertEqual(self.db.get_dashboard_summary()["submitted_count"], 2)

    def test_earlier_today_is_overdue(self):
        self.now = self.now.replace(hour=14, minute=0, second=0)
        self.add_task("morning", self.now - timedelta(hours=2))
        self.assertEqual(self.counts(), (0, 0, 1))

    def test_tomorrow_within_24_hours_is_upcoming(self):
        self.now = self.now.replace(hour=18, minute=0, second=0)
        self.add_task("tomorrow", self.now + timedelta(hours=16))
        self.assertEqual(self.counts(), (1, 1, 0))

    def test_inclusive_window_and_exclusions(self):
        self.add_task("now", self.now)
        self.add_task("limit", self.now + timedelta(hours=24))
        self.add_task("later", self.now + timedelta(hours=24, seconds=1))
        self.add_task("no date", None)
        self.add_task("done", self.now - timedelta(hours=1), SubmissionStatus.SUBMITTED)
        self.add_task("graded", self.now, SubmissionStatus.GRADED)
        self.assertEqual(self.counts(), (4, 2, 0))
