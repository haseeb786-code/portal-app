import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from core.auth import OdoCustAuth


class UpdateEnvSessionIdTests(unittest.TestCase):
    def update_env(self, initial_content, value):
        with TemporaryDirectory() as directory:
            original_directory = os.getcwd()
            try:
                os.chdir(directory)
                env_path = Path(".env")
                env_path.write_text(initial_content, encoding="utf-8")
                auth = OdoCustAuth("https://example.invalid")
                with patch.object(auth.session, "request", side_effect=AssertionError("offline test")):
                    auth._update_env_session_id(value)
                auth.session.close()
                return env_path.read_text(encoding="utf-8")
            finally:
                os.chdir(original_directory)

    def test_existing_value_is_replaced_verbatim(self):
        for value in (r"sample\1_value", r"sample\g<0>_value", "ordinary-sample"):
            with self.subTest(value=value):
                initial = "FIRST=value\nODOCUST_SESSION_ID=old\nLAST=value\n"
                self.assertEqual(
                    self.update_env(initial, value),
                    f"FIRST=value\nODOCUST_SESSION_ID={value}\nLAST=value\n",
                )

    def test_missing_key_is_appended(self):
        self.assertEqual(
            self.update_env("OTHER=value\n", r"sample\1_value"),
            "OTHER=value\nODOCUST_SESSION_ID=sample\\1_value\n",
        )


if __name__ == "__main__":
    unittest.main()
