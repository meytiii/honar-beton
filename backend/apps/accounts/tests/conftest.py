import pytest


class CapturingSMSProvider:
    def __init__(self):
        self.sent = []
        self.error = None

    def send_otp(self, phone_number, code):
        if self.error is not None:
            raise self.error
        self.sent.append((phone_number, code))


@pytest.fixture
def sms_provider(monkeypatch):
    provider = CapturingSMSProvider()
    monkeypatch.setattr("apps.accounts.sms.get_sms_provider", lambda: provider)
    return provider
