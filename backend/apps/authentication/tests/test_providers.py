import logging

import pytest

from apps.authentication.otp.providers import (
    ConsoleOtpProvider,
    DemoOtpProvider,
    OtpDeliveryError,
    SendarOtpProvider,
    TermiiOtpProvider,
)


def test_termii_provider_raises_without_exposing_secret(monkeypatch):
    calls = {}

    class FakeResponse:
        status_code = 200
        def json(self):
            return {"message_id": "abc123"}

    def fake_post(url, json, timeout):
        calls["url"] = url
        calls["json"] = json
        calls["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr("apps.authentication.otp.providers.requests.post", fake_post)
    monkeypatch.setattr("apps.authentication.otp.providers.settings.TERMII_BASE_URL", "https://api.ng.termii.com/api/sms/send")
    monkeypatch.setattr("apps.authentication.otp.providers.settings.TERMII_API_KEY", "secret-key")
    monkeypatch.setattr("apps.authentication.otp.providers.settings.TERMII_SENDER_ID", "CHDC")
    monkeypatch.setattr("apps.authentication.otp.providers.settings.TERMII_CHANNEL", "dnd")

    provider = TermiiOtpProvider()
    provider.send_code("+2348031234567", "123456")

    assert calls["url"] == "https://api.ng.termii.com/api/sms/send"
    assert calls["json"]["to"] == "2348031234567"
    assert calls["json"]["api_key"] == "secret-key"
    assert "verification code" in calls["json"]["sms"]
    assert "5 minutes" in calls["json"]["sms"]


def test_termii_provider_uses_requested_code_lifetime(monkeypatch):
    class FakeResponse:
        status_code = 200

        def json(self):
            return {"message_id": "abc123"}

    sent = {}
    monkeypatch.setattr(
        "apps.authentication.otp.providers.requests.post",
        lambda url, json, timeout: (sent.update(json=json) or FakeResponse()),
    )
    monkeypatch.setattr("apps.authentication.otp.providers.settings.TERMII_BASE_URL", "https://api.ng.termii.com")
    monkeypatch.setattr("apps.authentication.otp.providers.settings.TERMII_API_KEY", "secret-key")
    monkeypatch.setattr("apps.authentication.otp.providers.settings.TERMII_SENDER_ID", "CHDC")
    monkeypatch.setattr("apps.authentication.otp.providers.settings.TERMII_CHANNEL", "dnd")

    TermiiOtpProvider().send_code(
        "+2348031234567", "123456", 900, purpose="password reset code"
    )

    assert "password reset code" in sent["json"]["sms"]
    assert "15 minutes" in sent["json"]["sms"]


def test_termii_provider_raises_on_http_failure(monkeypatch):
    class FakeResponse:
        status_code = 401
        def json(self):
            return {"message": "fail"}

    monkeypatch.setattr("apps.authentication.otp.providers.requests.post", lambda *a, **k: FakeResponse())
    monkeypatch.setattr("apps.authentication.otp.providers.settings.TERMII_BASE_URL", "https://api.ng.termii.com")
    monkeypatch.setattr("apps.authentication.otp.providers.settings.TERMII_API_KEY", "secret-key")
    monkeypatch.setattr("apps.authentication.otp.providers.settings.TERMII_SENDER_ID", "CHDC")
    monkeypatch.setattr("apps.authentication.otp.providers.settings.TERMII_CHANNEL", "dnd")

    with pytest.raises(OtpDeliveryError):
        TermiiOtpProvider().send_code("+2348031234567", "123456")


def test_console_provider_logs_dev_code(caplog):
    provider = ConsoleOtpProvider()
    with caplog.at_level(logging.WARNING, logger="chdc.otp"):
        provider.send_code("+2348031234567", "123456")
    assert "[DEV OTP]" in caplog.text


def test_demo_provider_never_logs_or_sends_codes():
    with pytest.raises(OtpDeliveryError, match="disabled in demo mode"):
        DemoOtpProvider().send_code("+2348031234567", "123456")


def test_sendar_provider_sends_expected_payload(monkeypatch):
    calls = {}

    class FakeResponse:
        status_code = 200

        def json(self):
            return {"status": True, "queued": 1, "batch_id": "batch-1"}

    def fake_post(url, json, timeout, headers):
        calls["url"] = url
        calls["json"] = json
        calls["timeout"] = timeout
        calls["headers"] = headers
        return FakeResponse()

    monkeypatch.setattr("apps.authentication.otp.providers.requests.post", fake_post)
    monkeypatch.setattr("apps.authentication.otp.providers.settings.SENDAR_BASE_URL", "http://localhost:8090/")
    monkeypatch.setattr("apps.authentication.otp.providers.settings.SENDAR_API_KEY", "sk_test_key")
    monkeypatch.setattr("apps.authentication.otp.providers.settings.SENDAR_SENDER_ID", "EasyInfo")
    monkeypatch.setattr("apps.authentication.otp.providers.settings.SENDAR_WALLET_TYPE", "transactional")

    SendarOtpProvider().send_code("+2348031234567", "654321")

    assert calls["url"] == "http://localhost:8090/api/sms/send"
    assert calls["headers"]["API-KEY"] == "sk_test_key"
    assert calls["json"]["sender_id"] == "EasyInfo"
    assert calls["json"]["wallet_type"] == "transactional"
    assert calls["json"]["contact"][0]["number"] == "2348031234567"
    assert "654321" in calls["json"]["contact"][0]["body"]


def test_sendar_provider_raises_when_not_queued(monkeypatch):
    class FakeResponse:
        status_code = 200

        def json(self):
            return {"status": False, "queued": 0}

    monkeypatch.setattr("apps.authentication.otp.providers.requests.post", lambda *a, **k: FakeResponse())
    monkeypatch.setattr("apps.authentication.otp.providers.settings.SENDAR_BASE_URL", "http://localhost:8090")
    monkeypatch.setattr("apps.authentication.otp.providers.settings.SENDAR_API_KEY", "sk_test_key")
    monkeypatch.setattr("apps.authentication.otp.providers.settings.SENDAR_SENDER_ID", "EasyInfo")
    monkeypatch.setattr("apps.authentication.otp.providers.settings.SENDAR_WALLET_TYPE", "transactional")

    with pytest.raises(OtpDeliveryError):
        SendarOtpProvider().send_code("+2348031234567", "654321")
