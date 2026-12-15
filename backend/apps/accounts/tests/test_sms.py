import json
import urllib.error

import pytest

from apps.accounts.sms import SMSDeliveryError, SmsIrProvider


class FakeResponse:
    def __init__(self, body=b'{"status": 1}', status=200):
        self.body = body
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self):
        return self.body


def test_sms_ir_provider_posts_bulk_message(monkeypatch):
    captured = {}

    def fake_urlopen(request, timeout):
        captured["request"] = request
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    provider = SmsIrProvider(
        api_key="test-key",
        line_number="30001234",
        base_url="https://api.sms.ir/",
        timeout=5,
    )
    provider.send_otp("+989121234567", "12345")

    request = captured["request"]
    assert request.full_url == "https://api.sms.ir/v1/send/bulk"
    assert request.get_method() == "POST"
    headers = {key.lower(): value for key, value in request.header_items()}
    assert headers["x-api-key"] == "test-key"
    payload = json.loads(request.data.decode("utf-8"))
    assert payload["mobiles"] == ["09121234567"]
    assert payload["lineNumber"] == 30001234
    assert "12345" in payload["messageText"]
    assert captured["timeout"] == 5


def test_sms_ir_provider_wraps_network_error(monkeypatch):
    def fake_urlopen(request, timeout):
        raise urllib.error.URLError("network down")

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    provider = SmsIrProvider(api_key="test-key", line_number="30001234")
    with pytest.raises(SMSDeliveryError):
        provider.send_otp("+989121234567", "12345")


def test_sms_ir_provider_rejects_error_payload(monkeypatch):
    monkeypatch.setattr(
        "urllib.request.urlopen",
        lambda request, timeout: FakeResponse(body=b'{"status": 0, "message": "bad"}'),
    )
    provider = SmsIrProvider(api_key="test-key", line_number="30001234")
    with pytest.raises(SMSDeliveryError):
        provider.send_otp("+989121234567", "12345")


def test_sms_ir_provider_requires_credentials():
    provider = SmsIrProvider(api_key="", line_number="", base_url="https://api.sms.ir")
    with pytest.raises(SMSDeliveryError):
        provider.send_otp("+989121234567", "12345")
