import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from core.models import AcademicActivity, ActivityType


class DeadlineTimezoneTest(unittest.TestCase):
    def test_deadline_helpers_accept_naive_and_aware_datetimes(self):
        offset = timezone(timedelta(hours=5, minutes=30))
        now = datetime(2026, 3, 20, 12, tzinfo=timezone.utc)

        def clock(tz=None):
            return now.astimezone(tz) if tz is not None else now.replace(tzinfo=None)

        with patch("core.models.datetime") as model_datetime:
            model_datetime.now.side_effect = clock
            for zone in (None, timezone.utc, offset):
                for hours in (5, -1):
                    d = clock(zone) + timedelta(hours=hours)
                    with self.subTest(zone=zone, hours=hours):
                        activity = self.activity(d)
                        self.assertEqual(activity.remaining_hours, hours)
                        self.assertEqual(activity.is_overdue, hours < 0)
                        self.assertEqual(
                            activity.remaining_str(), "5 hrs" if hours > 0 else "⚠️ Overdue"
                        )

    def test_no_deadline(self):
        activity = self.activity(None)
        self.assertIsNone(activity.remaining_hours)
        self.assertFalse(activity.is_overdue)
        self.assertEqual(activity.remaining_str(), "No deadline specified")

    @staticmethod
    def activity(deadline):
        return AcademicActivity(
            activity_id="synthetic",
            course_id="course",
            course_name="Course",
            activity_type=ActivityType.ASSIGNMENT,
            title="Assignment",
            deadline=deadline,
        )


if __name__ == "__main__":
    unittest.main()
