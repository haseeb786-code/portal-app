import unittest

from core.models import AcademicActivity, ActivityType, PriorityLevel
from engine.priority import PriorityClassifier


class UrgencyTests(unittest.TestCase):
    def test_whole_words_in_title_and_description(self):
        for title, description, expected in [
            ("Unimportant optional reading", "", PriorityLevel.NORMAL),
            ("Reading", "nonmandatory", PriorityLevel.NORMAL),
            ("IMPORTANT: notice", "", PriorityLevel.HIGH),
            ("Reading", "See the final list.", PriorityLevel.HIGH),
            ("Meeting", " Proposal defense ", PriorityLevel.HIGH),
        ]:
            with self.subTest(title=title, description=description):
                item = AcademicActivity("1", "c", "Math", ActivityType.ANNOUNCEMENT, title, description)
                self.assertEqual(PriorityClassifier.classify(item), expected)
