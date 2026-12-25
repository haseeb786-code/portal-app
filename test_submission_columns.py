import unittest
from datetime import datetime
from core.models import Course
from core.extractor import OdoCustExtractor


class SubmissionColumnsTests(unittest.TestCase):
    def test_compact_table_does_not_reuse_submission_date_as_posted_date(self):
        html = """<table><tr><th>Sr No.</th><th>Title</th><th>Submission Date</th><th>Submission Status</th></tr>
        <tr><td>1</td><td>Homework</td><td>2026-10-15 23:59</td><td>Pending</td></tr></table>"""
        [item] = OdoCustExtractor("https://example.invalid").parse_submissions(html,Course("c1","Synthetic"))
        self.assertIsNone(item.posted_date)
        self.assertEqual(item.deadline,datetime(2026,10,15,23,59))
        self.assertEqual(item.attachment_url,"")

    def test_specific_posted_and_action_columns_are_preserved(self):
        html = """<table><tr><th>Title</th><th>Posted Date</th><th>Submission Date</th><th>Submission Status</th><th>Action</th></tr>
        <tr><td>Homework</td><td>2026-10-01 09:00</td><td>2026-10-15 23:59</td><td>Pending</td><td><a href="/file">Draft</a></td></tr></table>"""
        [item] = OdoCustExtractor("https://example.invalid").parse_submissions(html,Course("c1","Synthetic"))
        self.assertEqual(item.posted_date,datetime(2026,10,1,9))
        self.assertEqual(item.deadline,datetime(2026,10,15,23,59))
        self.assertEqual(item.attachment_url,"https://example.invalid/file")
