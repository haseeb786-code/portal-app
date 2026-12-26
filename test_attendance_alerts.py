import unittest

from core.models import Course
from notifier.formatter import NotificationFormatter


class AttendanceAlertTests(unittest.TestCase):
    def alert(self, old_pct, new_pct):
        course = Course("c1", "Operating Systems", attendance_pct=new_pct)
        return NotificationFormatter.format_attendance_alert(course, old_pct, new_pct)

    def test_improvement_and_unchanged_attendance(self):
        for old_pct, new_pct, expected in (
            (76.0, 82.0, "improved"),
            (72.0, 75.0, "improved"),
            (82.0, 82.0, "unchanged"),
        ):
            with self.subTest(old_pct=old_pct, new_pct=new_pct):
                message = self.alert(old_pct, new_pct)
                self.assertIn(expected, message)
                self.assertIn("Previous Attendance", message)
                self.assertIn(f"{old_pct:.1f}%", message)
                self.assertNotIn("decline", message)
                self.assertNotIn("📉", message)
                self.assertNotIn("CRITICAL", message)

    def test_decline_to_threshold_is_not_critical(self):
        message = self.alert(82.0, 75.0)
        self.assertIn("Attendance decline detected", message)
        self.assertIn("📉", message)
        self.assertNotIn("CRITICAL", message)

    def test_below_threshold_takes_priority_regardless_of_trend(self):
        for old_pct in (None, 70.0, 74.9, 82.0):
            with self.subTest(old_pct=old_pct):
                message = self.alert(old_pct, 74.9)
                self.assertIn("CRITICAL ATTENDANCE", message)
                self.assertIn("below the 75%", message)
                self.assertNotIn("decline detected", message)
                if old_pct is None or old_pct <= 74.9:
                    self.assertNotIn("dropped", message)
                    self.assertNotIn("📉", message)

    def test_first_reading_does_not_imply_a_trend(self):
        message = self.alert(None, 82.0)
        self.assertIn("82.0%", message)
        self.assertNotIn("Previous Attendance", message)
        self.assertNotIn("decline", message)
        self.assertNotIn("improved", message)
        self.assertNotIn("unchanged", message)
