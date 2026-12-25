import importlib
import os
import unittest
from unittest.mock import patch

import config


def reload_with(env):
    with patch.dict(os.environ, env):
        if "ODOCUST_EMAIL" not in env:
            os.environ.pop("ODOCUST_EMAIL", None)
        return importlib.reload(config).ODOCUST_EMAIL


class OdocustEmailTests(unittest.TestCase):
    def tearDown(self):
        importlib.reload(config)

    def test_empty_username_gives_empty_email(self):
        self.assertEqual(reload_with({"ODOCUST_USERNAME": ""}), "")

    def test_whitespace_username_gives_empty_email(self):
        self.assertEqual(reload_with({"ODOCUST_USERNAME": "   "}), "")

    def test_username_derives_email(self):
        self.assertEqual(
            reload_with({"ODOCUST_USERNAME": "student123"}),
            "student123@cust.pk",
        )

    def test_explicit_email_is_preserved(self):
        self.assertEqual(
            reload_with(
                {
                    "ODOCUST_USERNAME": "",
                    "ODOCUST_EMAIL": "person@example.com",
                }
            ),
            "person@example.com",
        )


if __name__ == "__main__":
    unittest.main()
