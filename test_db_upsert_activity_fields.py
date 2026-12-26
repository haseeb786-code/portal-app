import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from core.database import Database
from core.models import AcademicActivity, ActivityType, Course


class ActivityUpdateTests(unittest.TestCase):
    def test_updates_type_and_preserves_missing_posted_date(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Database(str(Path(directory) / "test.db"))
            db.upsert_course(Course(course_id="c1", name="CS"))
            db.upsert_activity(AcademicActivity("a1", "c1", "CS", ActivityType.OTHER, "Task"))
            date = datetime(2026, 5, 1, 9, 0)
            db.upsert_activity(AcademicActivity("a1", "c1", "CS", ActivityType.ASSIGNMENT, "Task", posted_date=date))
            saved = db.get_activity("a1")
            self.assertEqual(saved.activity_type, ActivityType.ASSIGNMENT)
            self.assertEqual(saved.posted_date, date)
            db.upsert_activity(AcademicActivity("a1", "c1", "CS", ActivityType.OTHER, "Task", posted_date=None))
            saved = db.get_activity("a1")
            self.assertEqual(saved.activity_type, ActivityType.OTHER)
            self.assertEqual(saved.posted_date, date)
