import tempfile
import unittest
from pathlib import Path

from core.database import Database
from core.models import NotificationRecord, PriorityLevel


class DatabaseLimitTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.db = Database(str(Path(directory.name) / "test.db"))
        for activity in ("first", "second"):
            self.db.log_notification(
                NotificationRecord(activity, "NEW", PriorityLevel.NORMAL, "hello", "SENT")
            )
            self.db.save_rubric_audit({}, activity_id=activity)

    def test_nonpositive_limits_return_no_rows(self):
        for query in (self.db.get_recent_notifications, self.db.get_recent_audits):
            for limit in (-1, 0):
                with self.subTest(query=query.__name__, limit=limit):
                    self.assertEqual(query(limit=limit), [])

    def test_positive_limits_keep_newest_rows_first(self):
        for query in (self.db.get_recent_notifications, self.db.get_recent_audits):
            with self.subTest(query=query.__name__):
                self.assertEqual([row["activity_id"] for row in query(limit=1)], ["second"])
                self.assertEqual([row["activity_id"] for row in query()], ["second", "first"])
