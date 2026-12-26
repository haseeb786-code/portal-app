import unittest

from notifier.whatsapp import (
    CallMeBotWhatsAppNotifier,
    ConsoleLogNotifier,
    GreenApiWhatsAppNotifier,
    TelegramNotifier,
    TwilioWhatsAppNotifier,
    get_whatsapp_notifier,
)


class NotifierSelectionTests(unittest.TestCase):
    def test_missing_blank_or_unknown_provider_uses_console(self):
        for provider in (None, "", "   ", "unknown"):
            with self.subTest(provider=provider):
                self.assertIsInstance(get_whatsapp_notifier(provider), ConsoleLogNotifier)

    def test_known_providers_and_aliases(self):
        for provider, expected in (
            ("  TELEGRAM  ", TelegramNotifier),
            ("telegram_callmebot", TelegramNotifier),
            ("twilio", TwilioWhatsAppNotifier),
            ("greenapi", GreenApiWhatsAppNotifier),
            ("callmebot", CallMeBotWhatsAppNotifier),
            ("whatsapp", CallMeBotWhatsAppNotifier),
        ):
            with self.subTest(provider=provider):
                self.assertIsInstance(get_whatsapp_notifier(provider), expected)
