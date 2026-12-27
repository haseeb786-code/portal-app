import unittest
from unittest.mock import patch

from notifier.whatsapp import TwilioWhatsAppNotifier


class TwilioWhatsAppPrefixWhitespaceTests(unittest.TestCase):
    def test_sender_normalizes_none_and_prefixed_whitespace(self):
        self.assertEqual(
            TwilioWhatsAppNotifier("sid", "token", "  WHATSAPP: +12025550100  ").from_number,
            "whatsapp:+12025550100",
        )
        self.assertEqual(TwilioWhatsAppNotifier("sid", "token", None).from_number, "")

    @patch("notifier.whatsapp.requests.post")
    def test_recipient_normalizes_case_and_whitespace(self, post):
        post.return_value.status_code = 201
        notifier = TwilioWhatsAppNotifier("sid", "token", " +12025550100 ")

        self.assertTrue(notifier.send_message("  WHATSAPP: +12025550101  ", "Test"))

        post.assert_called_once()
        self.assertEqual(post.call_args.kwargs["data"]["From"], "whatsapp:+12025550100")
        self.assertEqual(post.call_args.kwargs["data"]["To"], "whatsapp:+12025550101")

    @patch("notifier.whatsapp.requests.post")
    def test_blank_sender_returns_false_without_post(self, post):
        notifier = TwilioWhatsAppNotifier("sid", "token", None)

        self.assertFalse(notifier.send_message("+12025550101", "Test"))
        post.assert_not_called()


if __name__ == "__main__":
    unittest.main()
