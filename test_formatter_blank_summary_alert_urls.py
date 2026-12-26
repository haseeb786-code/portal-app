import unittest

from notifier.formatter import NotificationFormatter


class FormatterUrlTests(unittest.TestCase):
    def test_empty_urls_are_omitted(self):
        for url in (None, "", "   "):
            with self.subTest(url=url):
                summary = NotificationFormatter.format_daily_summary([], [], [], [], url)
                alert = NotificationFormatter.format_system_alert("Session expired", url)
                self.assertNotIn("Open ODOCUST Dashboard", summary)
                self.assertNotIn("*Portal:*", alert)

    def test_urls_are_present_and_trimmed(self):
        url = " https://example.test/ "
        summary = NotificationFormatter.format_daily_summary([], [], [], [], url)
        alert = NotificationFormatter.format_system_alert("Session expired", url)
        self.assertIn("*Open ODOCUST Dashboard:* https://example.test/", summary)
        self.assertIn("*Portal:* https://example.test/", alert)
