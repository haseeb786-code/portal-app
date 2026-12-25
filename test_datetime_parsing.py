import unittest
from datetime import datetime

from core.extractor import OdoCustExtractor


class DateParsingTests(unittest.TestCase):
    def test_portal_deadlines(self):
        parser = OdoCustExtractor("https://example.invalid")
        for text, time in [
            ("2026-09-28 11:59 PM", (23, 59)),
            ("2026-09-28 12:01:23 AM", (0, 1, 23)),
            ("28-09-2026 01:15 PM", (13, 15)),
            ("28th Sept 2026", (0, 0)),
            ("28 sEPT. 2026 12:00 PM", (12, 0)),
            ("28 September 2026 09:30 AM", (9, 30)),
            ("2026-09-28 23:59", (23, 59)),
            ("28/09/2026 11:59 PM", (23, 59)),
        ]:
            with self.subTest(text=text):
                self.assertEqual(parser._parse_datetime(text), datetime(2026, 9, 28, *time))
