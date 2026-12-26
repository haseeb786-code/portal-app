"""Offline regressions for classified activity priority persistence."""
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

import config
from core.database import Database
from core.models import AcademicActivity, ActivityType, Course, PriorityLevel, SubmissionStatus
from engine.monitor import AcademicMonitorAgent


class MonitorPriorityTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.db = Database(str(Path(self.temp_dir.name) / "test.db"))
        self.db.set_setting("daily_summary_enabled", "false")
        self.course = Course("c1", "Example Course")

        auth = Mock()
        auth.base_url = "https://example.invalid"
        session = auth.get_authenticated_session.return_value
        session.get.return_value = Mock(status_code=200, text="<html>synthetic</html>")
        self.extractor = Mock()
        self.extractor.parse_dashboard_courses.return_value = [self.course]
        self.extractor.parse_academic_results.return_value = {}
        self.extractor.parse_announcements.return_value = []
        self.extractor.parse_assessments.return_value = []
        self.extractor.parse_materials.return_value = []
        self.notifier = Mock()
        self.notifier.send_message.return_value = True

        with patch.object(config, "REMINDER_HOURS", []), \
             patch("engine.monitor.DocumentDownloader"), \
             patch("engine.monitor.AcademicAIAgent"):
            self.monitor = AcademicMonitorAgent(auth, self.db, self.extractor, self.notifier)
        self.monitor.ai_agent.analyze_document_and_summarize.return_value = ""

    def activity(self, activity_id, title, deadline=None):
        return AcademicActivity(
            activity_id, self.course.course_id, self.course.name,
            ActivityType.ASSIGNMENT, title, deadline=deadline,
            submission_status=SubmissionStatus.NOT_SUBMITTED,
        )

    def run_cycle(self, *activities):
        self.extractor.parse_submissions.return_value = list(activities)
        with patch("engine.monitor.time.sleep"):
            stats = self.monitor.run_check_cycle()
        self.assertEqual(stats["status"], "SUCCESS")
        return stats

    def test_new_urgent_and_fyp_priorities_are_saved(self):
        urgent = self.activity("urgent", "Due soon", datetime.now() + timedelta(hours=4))
        fyp = self.activity("fyp", "FYP proposal")
        normal = self.activity("normal", "Regular homework", datetime.now() + timedelta(days=7))
        stats = self.run_cycle(urgent, fyp, normal)
        self.assertEqual(stats["new_activities"], 3)
        expected = {"urgent": PriorityLevel.CRITICAL, "fyp": PriorityLevel.CRITICAL,
                    "normal": PriorityLevel.NORMAL}
        notifications = {n["activity_id"]: n["priority"] for n in self.db.get_recent_notifications()}
        for activity_id, priority in expected.items():
            with self.subTest(activity_id=activity_id):
                saved = self.db.get_activity(activity_id)
                self.assertEqual(saved.priority, priority)
                self.assertEqual(notifications[activity_id], priority.value)
                self.assertIsNotNone(saved.first_notified_at)

    def test_earlier_deadline_priority_and_notification_history_are_saved(self):
        original_deadline = datetime.now() + timedelta(days=8)
        earlier_deadline = original_deadline - timedelta(days=2)
        self.run_cycle(self.activity("task", "Homework", original_deadline))
        original = self.db.get_activity("task")
        self.assertEqual(original.priority, PriorityLevel.NORMAL)
        self.db.record_reminder_sent("task", 72)

        # Both deadlines are far away, so only change detection creates CRITICAL priority.
        stats = self.run_cycle(self.activity("task", "Homework", earlier_deadline))
        self.assertEqual(stats["new_activities"], 0)
        self.assertEqual(stats["changes_detected"], 1)
        saved = self.db.get_activity("task")
        self.assertEqual(saved.priority, PriorityLevel.CRITICAL)
        self.assertEqual(saved.deadline, earlier_deadline)
        self.assertEqual(saved.first_seen_at, original.first_seen_at)
        self.assertEqual(saved.first_notified_at, original.first_notified_at)
        self.assertEqual(saved.reminders_sent, [72])
        notifications = self.db.get_recent_notifications()
        self.assertEqual([n["notification_type"] for n in notifications], ["DEADLINE_CHANGE", "NEW"])
        self.assertEqual(notifications[0]["priority"], PriorityLevel.CRITICAL.value)

        # An unchanged later cycle reclassifies using the normal baseline.
        stats = self.run_cycle(self.activity("task", "Homework", earlier_deadline))
        self.assertEqual(stats["changes_detected"], 0)
        self.assertEqual(self.db.get_activity("task").priority, PriorityLevel.NORMAL)
        self.assertEqual(len(self.db.get_recent_notifications()), 2)


if __name__ == "__main__":
    unittest.main()
