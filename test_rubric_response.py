import unittest
from engine.rubric_auditor import RubricAuditor


class RubricResponseTests(unittest.TestCase):
    def parse(self,score,missing="None",formatting="No issues found."):
        raw = f"COVERAGE_SCORE: {score}\n\nMISSING_ITEMS:\n- {missing}\n\nFORMATTING_ISSUES:\n- {formatting}\n\nQUICK_SUMMARY:\nSynthetic summary."
        return object.__new__(RubricAuditor)._parse_gemini_response(raw,"synthetic.txt")

    def test_scores_are_bounded(self):
        for score,expected in ((-10,0),(0,0),(73,73),(100,100),(120,100)):
            with self.subTest(score=score):
                self.assertEqual(self.parse(score)["coverage_score"],expected)

    def test_placeholders_are_not_reported_as_findings(self):
        for value in ("None","N/A.","nil","no missing items.","No issues","No formatting issues."):
            with self.subTest(value=value):
                result = self.parse(80,value,value)
                self.assertEqual(result["missing_items"],[])
                self.assertEqual(result["formatting_issues"],[])

    def test_real_bullets_and_summary_are_retained(self):
        result = self.parse(80,"SQL","Add a title page")
        self.assertEqual(result["missing_items"],["SQL"])
        self.assertEqual(result["formatting_issues"],["Add a title page"])
        self.assertEqual(result["audit_result"],"Synthetic summary.")
