from typing import Protocol


class AlertSender(Protocol):
    def send(self, subject: str, body: str) -> None:
        ...


class SmsSender(Protocol):
    def send(self, to_e164: str, text: str) -> None:
        ...


class SmsDeliveryError(Exception):
    pass
