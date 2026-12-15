import time

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import User
from apps.accounts.sms import SMSDeliveryError

pytestmark = pytest.mark.django_db

REQUEST_URL = "/api/v1/auth/otp/request/"
VERIFY_URL = "/api/v1/auth/otp/verify/"
REFRESH_URL = "/api/v1/auth/token/refresh/"
ME_URL = "/api/v1/me/"
PHONE = "09121234567"
NORMALIZED_PHONE = "+989121234567"


def _request_otp(client, phone=PHONE):
    return client.post(REQUEST_URL, {"phone_number": phone}, format="json")


def _wrong_code(code):
    return "00000" if code != "00000" else "11111"


def test_otp_request_and_verify_issues_jwt_and_creates_user(sms_provider):
    client = APIClient()

    response = _request_otp(client)
    assert response.status_code == 200
    assert response.json()["expires_in"] == 120
    assert "code" not in response.json()
    assert len(sms_provider.sent) == 1
    sent_phone, code = sms_provider.sent[0]
    assert sent_phone == NORMALIZED_PHONE
    assert len(code) == 5 and code.isdigit()

    bad = client.post(
        VERIFY_URL,
        {"phone_number": PHONE, "code": _wrong_code(code)},
        format="json",
    )
    assert bad.status_code == 400
    assert bad.json()["error"]["code"] == "INVALID_OTP"
    assert bad.json()["error"]["details"]["remaining_attempts"] == 4

    verified = client.post(
        VERIFY_URL,
        {"phone_number": PHONE, "code": code},
        format="json",
    )
    assert verified.status_code == 200
    body = verified.json()
    assert body["user"]["phone_number"] == NORMALIZED_PHONE
    assert body["user"]["permissions"] == []
    assert User.objects.count() == 1
    user = User.objects.get()
    assert AccessToken(body["access"])["user_id"] == str(user.id)

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {body['access']}")
    me = client.get(ME_URL)
    assert me.status_code == 200
    assert me.json()["phone_number"] == NORMALIZED_PHONE

    refreshed = APIClient().post(REFRESH_URL, {"refresh": body["refresh"]}, format="json")
    assert refreshed.status_code == 200
    assert "access" in refreshed.json()

    reused = APIClient().post(
        VERIFY_URL,
        {"phone_number": PHONE, "code": code},
        format="json",
    )
    assert reused.status_code == 400
    assert reused.json()["error"]["code"] == "INVALID_OTP"


def test_existing_user_logs_in_without_duplicate(sms_provider):
    existing = User.objects.create_user(phone_number=PHONE, full_name="Existing")
    client = APIClient()
    assert _request_otp(client).status_code == 200
    code = sms_provider.sent[-1][1]

    response = client.post(
        VERIFY_URL,
        {"phone_number": PHONE, "code": code},
        format="json",
    )
    assert response.status_code == 200
    assert response.json()["user"]["id"] == str(existing.id)
    assert User.objects.count() == 1


def test_otp_request_rate_limited_per_phone(sms_provider):
    client = APIClient()

    first = _request_otp(client)
    assert first.status_code == 200

    second = _request_otp(client)
    assert second.status_code == 429
    assert second.json()["error"]["code"] == "RATE_LIMITED"
    assert int(second.headers["Retry-After"]) >= 1
    assert len(sms_provider.sent) == 1

    other = _request_otp(client, phone="09351234567")
    assert other.status_code == 200
    assert len(sms_provider.sent) == 2

    cache.delete(f"otp:rate:{NORMALIZED_PHONE}")
    retry = _request_otp(client)
    assert retry.status_code == 200
    assert len(sms_provider.sent) == 3


def test_invalid_phone_returns_validation_envelope(sms_provider):
    response = APIClient().post(REQUEST_URL, {"phone_number": "12345"}, format="json")
    assert response.status_code == 400
    body = response.json()["error"]
    assert body["code"] == "VALIDATION_ERROR"
    assert "phone_number" in body["details"]
    assert sms_provider.sent == []


def test_sms_failure_releases_rate_limit_and_otp(monkeypatch):
    class FailingProvider:
        def send_otp(self, phone_number, code):
            raise SMSDeliveryError("provider down")

    monkeypatch.setattr("apps.accounts.sms.get_sms_provider", lambda: FailingProvider())
    client = APIClient()

    failed = _request_otp(client)
    assert failed.status_code == 503
    assert failed.json()["error"]["code"] == "SMS_SERVICE_UNAVAILABLE"
    assert cache.get(f"otp:code:{NORMALIZED_PHONE}") is None
    assert cache.get(f"otp:rate:{NORMALIZED_PHONE}") is None


def test_otp_invalidated_after_max_attempts(sms_provider, settings):
    settings.OTP_MAX_VERIFY_ATTEMPTS = 3
    client = APIClient()
    assert _request_otp(client).status_code == 200
    code = sms_provider.sent[0][1]

    for attempt in (1, 2, 3):
        response = client.post(
            VERIFY_URL,
            {"phone_number": PHONE, "code": _wrong_code(code)},
            format="json",
        )
        assert response.status_code == 400
        assert response.json()["error"]["details"]["remaining_attempts"] == 3 - attempt

    valid = client.post(
        VERIFY_URL,
        {"phone_number": PHONE, "code": code},
        format="json",
    )
    assert valid.status_code == 400
    assert valid.json()["error"]["code"] == "INVALID_OTP"


def test_expired_otp_is_rejected(sms_provider):
    client = APIClient()
    assert _request_otp(client).status_code == 200
    code = sms_provider.sent[0][1]

    key = f"otp:code:{NORMALIZED_PHONE}"
    state = cache.get(key)
    state["expires_at"] = time.time() - 1
    cache.set(key, state, timeout=60)

    response = client.post(
        VERIFY_URL,
        {"phone_number": PHONE, "code": code},
        format="json",
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_OTP"
    assert cache.get(key) is None


def test_me_requires_authentication():
    response = APIClient().get(ME_URL)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTHENTICATION_FAILED"

    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION="Bearer not-a-real-token")
    invalid = client.get(ME_URL)
    assert invalid.status_code == 401
    assert invalid.json()["error"]["code"] == "AUTHENTICATION_FAILED"


def test_patch_me_updates_profile_and_validates_national_id():
    user = User.objects.create_user(phone_number=PHONE)
    token = AccessToken.for_user(user)
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    updated = client.patch(
        ME_URL,
        {
            "full_name": "  Ali Rezaei ",
            "national_id": "0012345678",
            "company_name": "Honar Co",
        },
        format="json",
    )
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Ali Rezaei"
    user.refresh_from_db()
    assert user.full_name == "Ali Rezaei"
    assert user.national_id == "0012345678"

    invalid = client.patch(ME_URL, {"national_id": "123"}, format="json")
    assert invalid.status_code == 400
    assert invalid.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "national_id" in invalid.json()["error"]["details"]
    user.refresh_from_db()
    assert user.national_id == "0012345678"
