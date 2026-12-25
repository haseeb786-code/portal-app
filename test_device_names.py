import unittest
from tempfile import TemporaryDirectory

from engine.downloader import DocumentDownloader


class DeviceNameTests(unittest.TestCase):
    def test_reserved_stems_and_lookalikes(self):
        with TemporaryDirectory() as folder:
            clean = DocumentDownloader(folder)._sanitize_filename
            for name in ("CON.pdf", "prn", "Aux.txt", "NUL", "com1.docx", "LPT9.tar.gz"):
                with self.subTest(name=name):
                    self.assertEqual(clean(name), "_" + name)
            for name in ("Console_Notes.pdf", "aux_helper.py", "COM10.txt", "lpt0"):
                with self.subTest(name=name):
                    self.assertEqual(clean(name), name)
