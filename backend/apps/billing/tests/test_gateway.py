import json
import urllib.error

import pytest

from apps.billing.gateways import (
    MockZarinpalGateway,
    ZarinpalGateway,
    get_payment_gateway,
)
from apps.core.exceptions import PaymentGatewayError


class FakeResponse:
    def __init__(self, payload, status=200):
        self.status = status
        self._body = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class FakeOpener:
    def __init__(self, payload=None, error=None, status=200):
        self.payload = payload
        self.error = error
        self.status = status
        self.calls = []

    def __call__(self, request, timeout=None):
        self.calls.append(
            {
                "url": request.full_url,
                "body": json.loads(request.data.decode("utf-8")),
                "method": request.get_method(),
                "timeout": timeout,
            }
        )
        if self.error is not None:
            raise self.error
        return FakeResponse(self.payload, status=self.status)


def _gateway(opener):
    return ZarinpalGateway(
        merchant_id="merchant-123",
        base_url="https://payment.zarinpal.test",
        timeout=7,
        opener=opener,
        callback_url="https://api.honarebeton.test/callback/",
    )


def test_zarinpal_request_converts_toman_to_rial_inside_gateway():
    opener = FakeOpener(
        payload={"data": {"code": 100, "authority": "A0000000000000001"}, "errors": []}
    )
    gateway = _gateway(opener)
    initiation = gateway.request_payment(
        amount_toman=123000,
        description="بیعانه سفارش",
        mobile="+989121234567",
    )
    assert initiation.authority == "A0000000000000001"
    assert (
        initiation.redirect_url
        == "https://payment.zarinpal.test/pg/StartPay/A0000000000000001"
    )
    assert len(opener.calls) == 1
    call = opener.calls[0]
    assert call["url"] == "https://payment.zarinpal.test/pg/v4/payment/request.json"
    assert call["method"] == "POST"
    assert call["timeout"] == 7
    assert call["body"]["merchant_id"] == "merchant-123"
    assert call["body"]["amount"] == 1230000
    assert call["body"]["callback_url"] == "https://api.honarebeton.test/callback/"
    assert call["body"]["description"] == "بیعانه سفارش"
    assert call["body"]["metadata"] == {"mobile": "+989121234567"}
    assert gateway.toman_to_rial(50000) == 500000
    assert gateway.build_redirect_url("A1").endswith("/pg/StartPay/A1")


def test_zarinpal_request_errors_raise_gateway_error():
    opener = FakeOpener(payload={"data": [], "errors": {"code": -9, "message": "bad"}})
    gateway = _gateway(opener)
    with pytest.raises(PaymentGatewayError) as exc_info:
        gateway.request_payment(amount_toman=1000)
    assert exc_info.value.status_code == 502

    missing_merchant = ZarinpalGateway(
        merchant_id="", base_url="https://payment.zarinpal.test", opener=opener
    )
    with pytest.raises(PaymentGatewayError):
        missing_merchant.request_payment(amount_toman=1000)

    invalid_payload = _gateway(FakeOpener(payload={"data": [], "errors": []}))
    with pytest.raises(PaymentGatewayError):
        invalid_payload.request_payment(amount_toman=1000)

    http_error = _gateway(FakeOpener(error=urllib.error.URLError("down")))
    with pytest.raises(PaymentGatewayError):
        http_error.request_payment(amount_toman=1000)

    server_error = _gateway(FakeOpener(payload={}, status=500))
    with pytest.raises(PaymentGatewayError):
        server_error.request_payment(amount_toman=1000)


def test_zarinpal_verify_converts_toman_to_rial_and_parses_codes():
    opener = FakeOpener(
        payload={"data": {"code": 100, "ref_id": 987654}, "errors": []}
    )
    gateway = _gateway(opener)
    verification = gateway.verify_payment(amount_toman=123000, authority="A0001")
    assert verification.success is True
    assert verification.reference_number == "987654"
    assert verification.code == 100
    call = opener.calls[0]
    assert call["url"] == "https://payment.zarinpal.test/pg/v4/payment/verify.json"
    assert call["body"]["merchant_id"] == "merchant-123"
    assert call["body"]["amount"] == 1230000
    assert call["body"]["authority"] == "A0001"

    already = _gateway(
        FakeOpener(payload={"data": {"code": 101, "ref_id": 111}, "errors": []})
    )
    assert already.verify_payment(amount_toman=1000, authority="A1").success is True

    rejected = _gateway(
        FakeOpener(payload={"data": [], "errors": {"code": -51, "message": "failed"}})
    )
    failed = rejected.verify_payment(amount_toman=1000, authority="A1")
    assert failed.success is False
    assert failed.code == -51

    network = _gateway(FakeOpener(error=urllib.error.URLError("down")))
    with pytest.raises(PaymentGatewayError):
        network.verify_payment(amount_toman=1000, authority="A1")

    missing_merchant = ZarinpalGateway(merchant_id="", opener=opener)
    with pytest.raises(PaymentGatewayError):
        missing_merchant.verify_payment(amount_toman=1000, authority="A1")


def test_mock_gateway_and_configuration_resolution(settings):
    settings.PAYMENT_GATEWAY = "mock"
    gateway = get_payment_gateway()
    assert isinstance(gateway, MockZarinpalGateway)
    initiation = gateway.request_payment(amount_toman=5000, callback_url="https://cb")
    assert initiation.authority.startswith("MOCK")
    assert initiation.authority in initiation.redirect_url
    assert (
        gateway.build_redirect_url(initiation.authority)
        == f"https://mock.zarinpal.local/pg/StartPay/{initiation.authority}"
    )
    verified = gateway.verify_payment(
        amount_toman=5000, authority=initiation.authority
    )
    assert verified.success is True
    assert verified.reference_number.startswith("MOCKREF-")
    assert (
        gateway.verify_payment(amount_toman=6000, authority=initiation.authority).success
        is False
    )
    assert gateway.verify_payment(amount_toman=5000, authority="NOPE").success is False

    settings.PAYMENT_GATEWAY = "zarinpal"
    assert isinstance(get_payment_gateway(), ZarinpalGateway)
    settings.PAYMENT_GATEWAY = "unknown"
    with pytest.raises(PaymentGatewayError):
        get_payment_gateway()
