import unittest

from core.extractor import OdoCustExtractor


class AttachmentUrlTests(unittest.TestCase):
    def test_resolve_links_and_rewrite_only_the_legacy_host(self):
        base = "https://portal.example.org"
        parser = OdoCustExtractor(base + "/")
        external = "https://example.org/file?next=https://odoo.cust.edu.pk/path"
        for href, expected in [
            ("student/file", base + "/student/file"),
            ("/student/file", base + "/student/file"),
            ("//cdn.example.org/file", "https://cdn.example.org/file"),
            ("http://odoo.cust.edu.pk/file?q=1", base + "/file?q=1"),
            (external, external),
            ("#section", ""),
            ("javascript:void(0)", ""),
            ("mailto:example@example.org", ""),
        ]:
            with self.subTest(href=href):
                self.assertEqual(parser._normalize_url(href), expected)
