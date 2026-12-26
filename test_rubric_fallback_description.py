import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from engine.rubric_auditor import RubricAuditor


class RubricFallbackTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        for patcher in (
            patch.dict("os.environ", {"GEMINI_API_KEY": ""}),
            patch("engine.rubric_auditor.SUBMISSIONS_DIR", self.root / "submissions"),
            patch("engine.rubric_auditor.DOWNLOADS_DIR", self.root / "downloads"),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.auditor = RubricAuditor(api_key="")
        self.draft = self.root / "draft.txt"
        self.draft.write_text(
            "Introduction, methodology, analysis, conclusion, references and 2 experiments.",
            encoding="utf-8",
        )
        self.description = "Architecture diagram required."

    def test_blank_attachments_keep_assignment_description(self):
        expected = self.auditor.audit_draft(str(self.draft), assignment_description=self.description)
        finding = f"Rubric point not addressed: {self.description}"
        self.assertIn(finding, expected["missing_items"])
        for text in ("", " \n\t  "):
            with self.subTest(text=text):
                attachment = self.root / "rubric.txt"
                attachment.write_text(text, encoding="utf-8")
                result = self.auditor.audit_draft(
                    str(self.draft), assignment_description=self.description,
                    assignment_file_path=str(attachment),
                )
                self.assertEqual(result["method"], "heuristic")
                self.assertEqual(result["missing_items"], expected["missing_items"])
                self.assertEqual(result["coverage_score"], expected["coverage_score"])

    def test_readable_attachment_still_takes_precedence(self):
        attachment = self.root / "rubric.txt"
        attachment.write_text("Testing plan required.", encoding="utf-8")
        result = self.auditor.audit_draft(
            str(self.draft), assignment_description=self.description,
            assignment_file_path=str(attachment),
        )
        self.assertIn("Rubric point not addressed: Testing plan required.", result["missing_items"])
        self.assertNotIn(f"Rubric point not addressed: {self.description}", result["missing_items"])

    def test_download_lookup_still_runs_when_no_rubric_is_available(self):
        attachment = self.root / "blank.txt"
        attachment.write_text(" \n", encoding="utf-8")
        downloads = self.root / "downloads"
        downloads.mkdir()
        (downloads / "SyntheticAssignment.txt").write_text(self.description, encoding="utf-8")
        result = self.auditor.audit_draft(
            str(self.draft), assignment_file_path=str(attachment),
            assignment_title="SyntheticAssignment",
        )
        self.assertIn(f"Rubric point not addressed: {self.description}", result["missing_items"])
