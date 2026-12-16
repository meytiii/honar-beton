import json
import urllib.error
import urllib.request
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from django.conf import settings

from apps.core.exceptions import PaymentGatewayError


@dataclass(frozen=True)
class PaymentInitiation:
    authority: str
    redirect_url: str


@dataclass(frozen=True)
class PaymentVerification:
    success: bool
    reference_number: str | None = None
    code: int | None = None
    message: str | None = None
    raw: dict = field(default_factory=dict)


class PaymentGateway(ABC):
    name = ""

    @abstractmethod
    def request_payment(
        self,
        *,
        amount_toman: int,
        callback_url: str | None = None,
        description: str = "",
        mobile: str | None = None,
    ) -> PaymentInitiation:
        raise NotImplementedError

    @abstractmethod
    def verify_payment(
        self, *, amount_toman: int, authority: str
    ) -> PaymentVerification:
        raise NotImplementedError

    @abstractmethod
    def build_redirect_url(self, authority: str) -> str:
        raise NotImplementedError


class ZarinpalGateway(PaymentGateway):
    """Zarinpal v4 REST adapter. Toman is converted to Rial only here."""

    name = "zarinpal"

    def __init__(
        self,
        merchant_id=None,
        base_url=None,
        timeout=None,
        opener=None,
        callback_url=None,
    ):
        self.merchant_id = (
            settings.ZARINPAL_MERCHANT_ID if merchant_id is None else merchant_id
        )
        self.base_url = (
            settings.ZARINPAL_BASE_URL if base_url is None else base_url
        ).rstrip("/")
        self.timeout = (
            settings.ZARINPAL_REQUEST_TIMEOUT_SECONDS
            if timeout is None
            else timeout
        )
        self.default_callback_url = (
            settings.ZARINPAL_CALLBACK_URL if callback_url is None else callback_url
        )
        self._opener = opener or urllib.request.urlopen

    @staticmethod
    def toman_to_rial(amount_toman):
        return int(amount_toman) * 10

    def build_redirect_url(self, authority: str) -> str:
        return f"{self.base_url}/pg/StartPay/{authority}"

    def request_payment(
        self,
        *,
        amount_toman: int,
        callback_url: str | None = None,
        description: str = "",
        mobile: str | None = None,
    ) -> PaymentInitiation:
        if not self.merchant_id:
            raise PaymentGatewayError(
                detail="شناسه پذیرنده درگاه زرین‌پال تنظیم نشده است."
            )
        callback = callback_url or self.default_callback_url
        if not callback:
            raise PaymentGatewayError(
                detail="آدرس بازگشت درگاه پرداخت تنظیم نشده است."
            )
        payload = {
            "merchant_id": self.merchant_id,
            "amount": self.toman_to_rial(amount_toman),
            "callback_url": callback,
            "description": description or "پرداخت هنر بتن",
        }
        if mobile:
            payload["metadata"] = {"mobile": mobile}
        response_data = self._post_json("/pg/v4/payment/request.json", payload)
        errors = response_data.get("errors")
        if errors:
            raise PaymentGatewayError(
                detail="درخواست پرداخت توسط درگاه رد شد.",
                details={"gateway": errors},
            )
        result = response_data.get("data") or {}
        authority = result.get("authority")
        if not authority:
            raise PaymentGatewayError(
                detail="پاسخ نامعتبر از درگاه پرداخت دریافت شد."
            )
        return PaymentInitiation(
            authority=authority,
            redirect_url=self.build_redirect_url(authority),
        )

    def verify_payment(
        self, *, amount_toman: int, authority: str
    ) -> PaymentVerification:
        if not self.merchant_id:
            raise PaymentGatewayError(
                detail="شناسه پذیرنده درگاه زرین‌پال تنظیم نشده است."
            )
        payload = {
            "merchant_id": self.merchant_id,
            "amount": self.toman_to_rial(amount_toman),
            "authority": authority,
        }
        response_data = self._post_json("/pg/v4/payment/verify.json", payload)
        errors = response_data.get("errors")
        if errors:
            code = errors.get("code")
            return PaymentVerification(
                success=False,
                code=int(code) if code is not None else None,
                message=str(errors.get("message") or ""),
                raw=response_data,
            )
        result = response_data.get("data") or {}
        code = result.get("code")
        success = code in (100, 101)
        return PaymentVerification(
            success=success,
            reference_number=(
                str(result.get("ref_id")) if success and result.get("ref_id") is not None else None
            ),
            code=int(code) if code is not None else None,
            message=None if success else "پرداخت تأیید نشد.",
            raw=response_data,
        )

    def _post_json(self, path: str, payload: dict) -> dict:
        request = urllib.request.Request(
            f"{self.base_url}{path}",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        try:
            with self._opener(request, timeout=self.timeout) as response:
                status_code = getattr(response, "status", 200)
                raw_body = response.read()
        except urllib.error.HTTPError as exc:
            raise PaymentGatewayError() from exc
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            raise PaymentGatewayError() from exc
        if status_code >= 400:
            raise PaymentGatewayError()
        try:
            data = json.loads(raw_body.decode("utf-8") if raw_body else "{}")
        except (ValueError, UnicodeDecodeError) as exc:
            raise PaymentGatewayError() from exc
        if not isinstance(data, dict):
            raise PaymentGatewayError()
        return data


class MockZarinpalGateway(PaymentGateway):
    """In-memory sandbox adapter used by tests and local development."""

    name = "mock"
    _sessions = {}
    fail_next_verify = False

    @classmethod
    def reset(cls):
        cls._sessions = {}
        cls.fail_next_verify = False

    def build_redirect_url(self, authority: str) -> str:
        return f"https://mock.zarinpal.local/pg/StartPay/{authority}"

    def request_payment(
        self,
        *,
        amount_toman: int,
        callback_url: str | None = None,
        description: str = "",
        mobile: str | None = None,
    ) -> PaymentInitiation:
        authority = f"MOCK{uuid.uuid4().hex[:24]}"
        type(self)._sessions[authority] = {
            "amount_toman": int(amount_toman),
            "callback_url": callback_url,
            "description": description,
        }
        return PaymentInitiation(
            authority=authority,
            redirect_url=self.build_redirect_url(authority),
        )

    def verify_payment(
        self, *, amount_toman: int, authority: str
    ) -> PaymentVerification:
        cls = type(self)
        if cls.fail_next_verify:
            cls.fail_next_verify = False
            return PaymentVerification(
                success=False, code=-1, message="تأیید آزمایشی ناموفق"
            )
        session = cls._sessions.get(authority)
        if session is None:
            return PaymentVerification(
                success=False, code=-30, message="تراکنش یافت نشد."
            )
        if int(session["amount_toman"]) != int(amount_toman):
            return PaymentVerification(
                success=False, code=-50, message="مبلغ تراکنش هم‌خوانی ندارد."
            )
        return PaymentVerification(
            success=True,
            reference_number=f"MOCKREF-{authority[-12:]}",
            code=100,
            raw={"authority": authority, "code": 100},
        )


def get_payment_gateway() -> PaymentGateway:
    configured = str(getattr(settings, "PAYMENT_GATEWAY", "zarinpal")).strip().lower()
    if configured in ("mock", "sandbox", "fake"):
        return MockZarinpalGateway()
    if configured == "zarinpal":
        return ZarinpalGateway()
    raise PaymentGatewayError(detail="درگاه پرداخت پیکربندی‌شده معتبر نیست.")
