import unittest
from unittest.mock import patch

from notifier.whatsapp import TwilioWhatsAppNotifier


class TwilioWhatsAppTests(unittest.TestCase):
    def setUp(self):
        self.notifier = TwilioWhatsAppNotifier("test-sid", "test-token", "+12025550100")

    @patch("notifier.whatsapp.requests.post")
    def test_blank_recipient_stops_before_post(self, post):
        for recipient in ("", "   ", "\t\n"):
            with self.subTest(recipient=recipient):
                with self.assertLogs("odocust.whatsapp", level="ERROR"):
                    self.assertFalse(self.notifier.send_message(recipient, "Test"))
                post.assert_not_called()

    @patch("notifier.whatsapp.requests.post")
    def test_recipient_has_exactly_one_whatsapp_prefix(self, post):
        post.return_value.status_code = 201
        for recipient in ("+12025550101", "whatsapp:+12025550101"):
            with self.subTest(recipient=recipient):
                post.reset_mock()
                self.assertTrue(self.notifier.send_message(recipient, "Test"))
                post.assert_called_once()
                self.assertEqual(post.call_args.kwargs["data"]["To"], "whatsapp:+12025550101")
