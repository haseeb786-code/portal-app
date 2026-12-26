import unittest
from unittest.mock import patch

from engine.ai_agent import AcademicAIAgent


class GPAQueryTests(unittest.TestCase):
    def setUp(self):
        with patch.dict("os.environ", {"GEMINI_API_KEY": ""}):
            self.agent = AcademicAIAgent()

    def project(self, **context):
        return self.agent._handle_gpa_query("gpa", {"current_cgpa": "3.1", "courses": [], **context})

    def test_decimal_string_matches_integer_projection(self):
        projection = self.project(completed_credits=104)
        self.assertIn("after 104 credit hours", projection)
        self.assertEqual(self.project(completed_credits="104.0"), projection)

    def test_fractional_credits_round_like_the_dashboard(self):
        self.assertEqual(self.project(completed_credits="103.75"), self.project(completed_credits=104))

    def test_missing_credits_keep_default(self):
        self.assertIn("after 100 credit hours", self.project())
