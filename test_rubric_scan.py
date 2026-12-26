import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from engine.rubric_auditor import RubricAuditor


class RubricScanTests(unittest.TestCase):
    def test_default_and_custom_draft_folders(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            default = root / "submissions"
            with patch("engine.rubric_auditor.SUBMISSIONS_DIR", default):
                with patch.dict("os.environ", {"GEMINI_API_KEY": ""}):
                    auditor = RubricAuditor()
                (default / "draft.txt").touch()
                custom = root / "custom"
                (custom / "notes").mkdir(parents=True)
                (custom / "z.md").touch()
                (custom / "notes" / "a.MD").touch()
                (custom / "ignore.png").touch()
                with patch.object(auditor, "audit_draft", side_effect=lambda path: {"path": path}):
                    self.assertEqual(auditor.scan_submissions_folder(), [{"path": str(default / "draft.txt")}])
                    self.assertEqual(auditor.scan_submissions_folder(submissions_dir=custom), [
                        {"path": str(custom / "notes" / "a.MD")},
                        {"path": str(custom / "z.md")},
                    ])
