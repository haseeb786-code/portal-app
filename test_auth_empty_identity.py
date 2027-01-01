import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

# playwright is only needed by core.auto_auth at import time; stub it if absent.
for _m in ("playwright", "playwright.sync_api"):
    try:
        __import__(_m)
    except ImportError:
        sys.modules[_m] = MagicMock()

from core.auth import AuthenticationError, OdoCustAuth


class EmptyIdentityTests(unittest.TestCase):
    def test_no_sso_attempt_without_username_or_email(self):
        with tempfile.TemporaryDirectory() as d:
            auth = OdoCustAuth("https://example.invalid", username="", password="secret",
                               email="", session_cache_file=str(Path(d) / "c.json"))
            with patch("core.auth.AutoLoginManager") as mgr:
                with self.assertRaises(AuthenticationError):
                    auth.get_authenticated_session()
                mgr.assert_not_called()

    def test_sso_still_attempted_with_username(self):
        with tempfile.TemporaryDirectory() as d:
            auth = OdoCustAuth("https://example.invalid", username="u1", password="secret",
                               session_cache_file=str(Path(d) / "c.json"))
            with patch("core.auth.AutoLoginManager") as mgr, \
                 patch.object(auth, "_login_with_credentials"):
                mgr.return_value.perform_microsoft_login.return_value = None
                with self.assertRaises(AuthenticationError):
                    auth.get_authenticated_session()
                mgr.return_value.perform_microsoft_login.assert_called_once_with(
                    "u1@cust.pk", "secret", headless=True)


if __name__ == "__main__":
    unittest.main()
