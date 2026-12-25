import tempfile
import unittest
import zipfile
from pathlib import Path
from engine.doc_parser import DocumentParser


class ZipIsolationTests(unittest.TestCase):
    def test_sibling_with_the_same_name_is_never_replaced_or_deleted(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sibling = root / "notes.txt"
            sibling.write_text("original sibling",encoding="utf-8")
            archive = root / "attachment.zip"
            with zipfile.ZipFile(archive,"w") as handle:
                handle.writestr("notes.txt","synthetic archive content")
            self.assertEqual(DocumentParser.extract_text(str(archive)),"synthetic archive content")
            self.assertTrue(sibling.exists())
            self.assertEqual(sibling.read_text(encoding="utf-8"),"original sibling")
            self.assertEqual({p.name for p in root.iterdir()},{"notes.txt","attachment.zip"})

    def test_nested_member_leaves_no_directories_and_respects_character_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "attachment.zip"
            with zipfile.ZipFile(archive,"w") as handle:
                handle.writestr("chapter/notes.TXT","abcdef")
            self.assertEqual(DocumentParser.extract_text(str(archive),max_chars=3),"abc")
            self.assertEqual([p.name for p in Path(directory).iterdir()],["attachment.zip"])
