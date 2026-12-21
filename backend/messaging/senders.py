import smtplib
import re
from dataclasses import dataclass

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.mail import EmailMessage, send_mail

from common.protocols import SmsDeliveryError


@dataclass(frozen=True)
class SentSms:
    to_e164: str
    text: str


class MemorySmsSender:
    def __init__(self):
        self.messages = []

    def send(self, to_e164, text):
        self.messages.append(SentSms(to_e164=to_e164, text=text))


class MailboxSmsSender:
    def send(self, to_e164, text):
        digits = re.sub(r"\D", "", to_e164)
        if not digits:
            raise ValueError("A valid E.164 number is required.")
        message = EmailMessage(
            subject=f"SMS to {to_e164}",
            body=text,
            from_email="sms@platform.test",
            to=[f"{digits}@sms.test"],
        )
        try:
            message.send(fail_silently=False)
        except (OSError, smtplib.SMTPException) as exc:
            raise SmsDeliveryError("SMS delivery failed.") from exc


class SmtpAlertSender:
    def send(self, subject, body):
        sent = send_mail(
            subject,
            body,
            settings.DEFAULT_FROM_EMAIL,
            [settings.ADMIN_ALERT_EMAIL],
            fail_silently=False,
        )
        if sent != 1:
            raise RuntimeError("The admin alert could not be sent.")


_memory_sms_sender = MemorySmsSender()


def get_sms_sender():
    backend = settings.SMS_BACKEND
    if backend == "memory":
        return _memory_sms_sender
    if backend == "mailbox":
        return MailboxSmsSender()
    raise ImproperlyConfigured(f"Unsupported SMS_BACKEND: {backend}")


def get_alert_sender():
    backend = settings.ALERT_BACKEND
    if backend == "smtp":
        return SmtpAlertSender()
    raise ImproperlyConfigured(f"Unsupported ALERT_BACKEND: {backend}")
