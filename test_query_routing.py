import unittest
from unittest.mock import patch

from engine.ai_agent import AcademicAIAgent


class QueryRoutingTests(unittest.TestCase):
    def setUp(self):
        with patch.dict("os.environ", {"GEMINI_API_KEY": ""}):
            self.agent = AcademicAIAgent(api_key="")
        self.context = {"courses": [], "pending_activities": []}

    def test_embedded_keywords_use_fallback(self):
        for query in ("How do I upgrade Python?", "bookmarks", "duet", "reassignment", "myfyp"):
            with self.subTest(query=query):
                answer = self.agent.answer_query(query, self.context)
                self.assertIn("active courses monitored", answer)

    def test_academic_queries_keep_their_routes(self):
        cases = {
            "GPA & Improvement Projection": ("my grade", "CGPA?", "grades", "final exams"),
            "no pending submissions": ("deadlines", "assignments", "quizzes", "What do I have?"),
            "FYP (Final Year Project) Status": ("FYP!", "design projects", "proposals"),
        }
        for expected, queries in cases.items():
            for query in queries:
                with self.subTest(query=query):
                    self.assertIn(expected, self.agent.answer_query(query, self.context))

    def test_false_positive_does_not_mask_a_later_intent(self):
        answer = self.agent.answer_query("Any deadlines for the upgrade?", self.context)
        self.assertIn("no pending submissions", answer)
