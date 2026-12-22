from django.core import mail
from django.test import SimpleTestCase, override_settings

from messaging import get_alert_sender, get_sms_sender


@override_settings(
    SMS_BACKEND="mailbox",
    ALERT_BACKEND="smtp",
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    DEFAULT_FROM_EMAIL="platform@platform.test",
    ADMIN_ALERT_EMAIL="admin@platform.test",
)
class MailboxSenderTests(SimpleTestCase):
    def setUp(self):
        mail.outbox.clear()

    def test_mailbox_sms_and_alert_share_the_email_outbox(self):
        get_sms_sender().send(
            "+2348000000001",
            "Your verification code is 123456. It expires in 10 minutes.",
        )
        get_alert_sender().send(
            "Emergency-contact key list changed",
            "An emergency-contact public key was added.",
        )

        self.assertEqual(len(mail.outbox), 2)
        sms, alert = mail.outbox
        self.assertEqual(sms.from_email, "sms@platform.test")
        self.assertEqual(sms.to, ["2348000000001@sms.test"])
        self.assertEqual(sms.subject, "SMS to +2348000000001")
        self.assertIn("123456", sms.body)
        self.assertEqual(alert.from_email, "platform@platform.test")
        self.assertEqual(alert.to, ["admin@platform.test"])
        self.assertNotIn("+2348000000001", alert.body)


@override_settings(SMS_BACKEND="memory")
class MemorySenderTests(SimpleTestCase):
    def test_memory_backend_keeps_messages_in_a_list(self):
        sender = get_sms_sender()
        sender.messages.clear()

        sender.send("+2348000000001", "test message")

        self.assertEqual(len(sender.messages), 1)
        self.assertEqual(sender.messages[0].to_e164, "+2348000000001")
        self.assertEqual(sender.messages[0].text, "test message")
