import json
import logging
import re
import urllib.error
import urllib.request
from abc import ABC, abstractmethod

from django.conf import settings
from django.utils.module_loading import import_string

logger = logging.getLogger(__name__)


class SMSDeliveryError(Exception):
    pass


class SMSProvider(ABC):
    @abstractmethod
    def send_otp(self, phone_number: str, code: str) -> None:
        raise NotImplementedError

    def send_message(self, phone_number: str, message: str) -> None:
        raise SMSDeliveryError("This SMS provider does not support generic messages.")


class ConsoleSMSProvider(SMSProvider):
    """Development mock provider. Logs the OTP instead of sending an SMS."""

    def send_otp(self, phone_number: str, code: str) -> None:
        logger.info("Mock OTP for %s: %s", phone_number, code)

    def send_message(self, phone_number: str, message: str) -> None:
        logger.info("Mock SMS for %s: %s", phone_number, message)


class SmsIrProvider(SMSProvider):
    def __init__(self, api_key=None, line_number=None, base_url=None, timeout=None):
        self.api_key = settings.SMS_IR_API_KEY if api_key is None else api_key
        self.line_number = settings.SMS_IR_LINE_NUMBER if line_number is None else line_number
        self.base_url = (
            settings.SMS_IR_BASE_URL if base_url is None else base_url
        ).rstrip("/")
        self.timeout = settings.SMS_REQUEST_TIMEOUT_SECONDS if timeout is None else timeout

    def send_otp(self, phone_number: str, code: str) -> None:
        self._send_bulk(phone_number, f"کد تایید هنر بتن: {code}")

    def send_message(self, phone_number: str, message: str) -> None:
        self._send_bulk(phone_number, message)

    def _send_bulk(self, phone_number: str, message_text: str) -> None:
        if not self.api_key or not self.line_number:
            raise SMSDeliveryError("sms.ir credentials are not configured.")

        mobile = re.sub(r"^\+98", "0", phone_number)
        body = json.dumps(
            {
                "lineNumber": int(self.line_number)
                if str(self.line_number).isdigit()
                else self.line_number,
                "messageText": message_text,
                "mobiles": [mobile],
                "sendDateTime": None,
            }
        ).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}/v1/send/bulk",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "X-API-KEY": self.api_key,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                status_code = getattr(response, "status", 200)
                raw_body = response.read()
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise SMSDeliveryError("Failed to call the sms.ir API.") from exc

        if status_code >= 400:
            raise SMSDeliveryError(f"sms.ir returned HTTP {status_code}.")

        try:
            payload = json.loads(raw_body.decode("utf-8")) if raw_body else {}
        except (ValueError, UnicodeDecodeError):
            payload = {}
        if isinstance(payload, dict) and payload.get("status") not in (None, 1, "1", 200, True):
            raise SMSDeliveryError("sms.ir rejected the message.")


def get_sms_provider() -> SMSProvider:
    provider_class = import_string(settings.SMS_PROVIDER_CLASS)
    return provider_class()
