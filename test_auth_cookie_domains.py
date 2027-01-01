import importlib.util
import sys
import unittest
from unittest.mock import MagicMock, patch

if importlib.util.find_spec("playwright") is None:  # only needed for live login
    for _mod in ("playwright", "playwright.sync_api"):
        sys.modules.setdefault(_mod, MagicMock())

from core.auth import OdoCustAuth


class SessionCookieDomainTests(unittest.TestCase):
    def test_custom_base_url_gets_session_cookie(self):
        auth = OdoCustAuth("https://portal.example.edu", session_id="sid", session_cache_file="nonexistent_cache.json")
        with patch.object(auth.session, "get") as get:
            get.return_value.status_code = 200
            get.return_value.headers = {}
            get.return_value.text = ""
            try:
                auth.is_session_valid()
            except Exception:
                pass
        domains = {c.domain for c in auth.session.cookies if c.name == "session_id"}
        self.assertIn("portal.example.edu", domains)

    def test_default_host_not_duplicated(self):
        auth = OdoCustAuth("https://tasjeel.cust.edu.pk")
        self.assertEqual(auth._session_cookie_domains(), ["tasjeel.cust.edu.pk", "odoo.cust.edu.pk"])


if __name__ == "__main__":
    unittest.main()
