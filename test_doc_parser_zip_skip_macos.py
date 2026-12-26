import tempfile
import unittest
import zipfile
from pathlib import Path

from engine.doc_parser import DocumentParser


class ZipExtractionTests(unittest.TestCase):
    def test_skips_metadata_and_empty_documents(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "docs.zip"
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr("__MACOSX/._notes.txt", "metadata")
                z.writestr("nested/._other.txt", "metadata")
                z.writestr("empty.txt", " \n")
                z.writestr("notes.txt", "Real assignment instructions")
            self.assertEqual(DocumentParser.extract_text(str(archive)), "Real assignment instructions")

    def test_returns_empty_if_no_readable_text(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "docs.zip"
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr("empty.txt", "  ")
                z.writestr("__MACOSX/._other.txt", "metadata")
            self.assertEqual(DocumentParser.extract_text(str(archive)), "")
