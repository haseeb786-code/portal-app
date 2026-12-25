import unittest

from config import DEFAULT_REMINDER_HOURS, parse_reminder_hours


class ParseReminderHoursTests(unittest.TestCase):
    def test_standard_values(self):
        self.assertEqual(parse_reminder_hours("72,48,24,12,6,3,1"), DEFAULT_REMINDER_HOURS)

    def test_trailing_comma(self):
        self.assertEqual(parse_reminder_hours("72,48,24,"), [72, 48, 24])

    def test_empty_string_falls_back_to_default(self):
        self.assertEqual(parse_reminder_hours(""), DEFAULT_REMINDER_HOURS)

    def test_blank_and_none_fall_back_to_default(self):
        self.assertEqual(parse_reminder_hours("   "), DEFAULT_REMINDER_HOURS)
        self.assertEqual(parse_reminder_hours(None), DEFAULT_REMINDER_HOURS)

    def test_non_positive_values_are_dropped(self):
        self.assertEqual(parse_reminder_hours("24,0,-6,1"), [24, 1])


if __name__ == "__main__":
    unittest.main()
