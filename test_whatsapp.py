import unittest
from unittest.mock import patch

from notifier.whatsapp import TwilioWhatsAppNotifier, get_whatsapp_notifier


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


@patch("notifier.whatsapp.requests")
class WhatsAppRecipientTests(unittest.TestCase):
    def test_callmebot_uses_explicit_or_default_digits(self, http):
        http.get.return_value.status_code = 200
        http.get.return_value.text = "success"
        notifier = get_whatsapp_notifier(
            "callmebot", callmebot_api_key="stub", callmebot_phone="+1 (202) 555.0100"
        )
        for recipient, digits in (
            ("(+1) 202.555-0101", "12025550101"),
            ("٠٠١ (２０２) 555-0101", "0012025550101"),
            ("", "12025550100"),
            (None, "12025550100"),
        ):
            with self.subTest(recipient=recipient):
                http.reset_mock()
                self.assertTrue(notifier.send_message(recipient, "A & B"))
                http.get.assert_called_once_with(
                    f"https://api.callmebot.com/whatsapp.php?phone={digits}&text=A+%26+B&apikey=stub",
                    timeout=20,
                )

    def test_greenapi_uses_digits_in_chat_id(self, http):
        http.post.return_value.status_code = 200
        notifier = get_whatsapp_notifier(
            "greenapi", greenapi_instance_id="id", greenapi_api_token="stub"
        )
        for recipient in ("(+1) 202.555-0101", "+١ (２０２) 555-0101"):
            with self.subTest(recipient=recipient):
                http.reset_mock()
                self.assertTrue(notifier.send_message(recipient, "hello"))
                http.post.assert_called_once()
                self.assertEqual(
                    http.post.call_args.kwargs["json"], {"chatId": "12025550101@c.us", "message": "hello"}
                )

    def test_no_usable_digits_make_no_request(self, http):
        for notifier in (
            get_whatsapp_notifier("greenapi", greenapi_instance_id="id", greenapi_api_token="stub"),
            get_whatsapp_notifier("callmebot", callmebot_api_key="stub", callmebot_phone=None),
        ):
            for recipient in (None, "", "  ", "(+).-", "unknown"):
                with self.subTest(provider=type(notifier).__name__, recipient=recipient):
                    http.reset_mock()
                    with self.assertLogs("odocust.whatsapp", level="ERROR"):
                        self.assertIs(notifier.send_message(recipient, "hello"), False)
                    http.get.assert_not_called()
                    http.post.assert_not_called()

    def test_invalid_explicit_number_does_not_redirect_to_default(self, http):
        notifier = get_whatsapp_notifier(
            "callmebot", callmebot_api_key="stub", callmebot_phone="+12025550100"
        )
        with self.assertLogs("odocust.whatsapp", level="ERROR"):
            self.assertIs(notifier.send_message("...", "hello"), False)
        http.get.assert_not_called()
