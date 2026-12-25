import unittest
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from core.models import AcademicActivity, ActivityType
from engine.downloader import DocumentDownloader


class AttachmentNameTests(unittest.TestCase):
    def test_title_extension_and_disposition_parameters(self):
        item = AcademicActivity("1", "c", "Math", ActivityType.MATERIAL, "Lecture 1.PDF")
        with TemporaryDirectory() as folder:
            downloader = DocumentDownloader(folder)
            for header, expected in [
                ("", "Lecture 1.PDF"),
                ('attachment; x_filename="wrong.pdf"; filename="right.pdf"', "right.pdf"),
                ("attachment; x-filename*=wrong.pdf; filename=right.pdf", "right.pdf"),
                ("attachment; filename=fallback.pdf; filename*=UTF-8''A%20B.pdf", "A B.pdf"),
            ]:
                with self.subTest(header=header):
                    response = SimpleNamespace(headers={
                        "Content-Type": "application/pdf", "Content-Disposition": header,
                    })
                    self.assertEqual(downloader._extract_filename(response, item), expected)
