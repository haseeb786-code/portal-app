import tempfile
import unittest
from pathlib import Path

from engine.rubric_auditor import RubricAuditor


class HeuristicSummaryTests(unittest.TestCase):
    def audit(self, rubric):
        # Avoid API clients and use only a synthetic local draft.
        auditor = object.__new__(RubricAuditor)
        auditor.client = None
        with tempfile.TemporaryDirectory() as directory:
            draft = Path(directory) / "synthetic.txt"
            draft.write_text("This is a short synthetic draft for offline tests.", encoding="utf-8")
            return auditor.audit_draft(str(draft), assignment_description=rubric)

    def test_summary_explains_truncated_findings(self):
        rubric = "\n".join(f"Requirement number {i} covering unique topic_{i}" for i in range(15))
        result = self.audit(rubric)
        self.assertEqual(len(result["missing_items"]), 10)
        self.assertEqual(len(result["formatting_issues"]), 3)
        self.assertIn("Found 20 missing rubric items (showing top 10)", result["audit_result"])
        self.assertIn("3 formatting issues.", result["audit_result"])
        self.assertEqual(result["coverage_score"], 0)

    def test_summary_matches_untruncated_findings(self):
        for count in (1, 5):
            with self.subTest(count=count):
                rubric = "\n".join(f"Requirement number {i} covering topic_{i}" for i in range(count))
                result = self.audit(rubric)
                self.assertEqual(len(result["missing_items"]), 5 + count)
                self.assertIn(
                    f"Found {len(result['missing_items'])} missing rubric items and "
                    f"{len(result['formatting_issues'])} formatting issues.",
                    result["audit_result"],
                )
                self.assertNotIn("showing top", result["audit_result"])
