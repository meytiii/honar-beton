from rest_framework import status
from rest_framework.exceptions import APIException


class APIError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "API_ERROR"
    default_detail = "خطایی رخ داد."

    def __init__(self, detail=None, code=None, details=None):
        self.details = details or {}
        super().__init__(detail=detail or self.default_detail, code=code or self.default_code)


class ValidationError(APIError):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "VALIDATION_ERROR"
    default_detail = "داده‌های ارسالی نامعتبر است."


class AuthenticationError(APIError):
    status_code = status.HTTP_401_UNAUTHORIZED
    default_code = "AUTHENTICATION_FAILED"
    default_detail = "احراز هویت ناموفق بود."


class PermissionDeniedError(APIError):
    status_code = status.HTTP_403_FORBIDDEN
    default_code = "PERMISSION_DENIED"
    default_detail = "شما مجوز انجام این عملیات را ندارید."


class NotFoundError(APIError):
    status_code = status.HTTP_404_NOT_FOUND
    default_code = "NOT_FOUND"
    default_detail = "مورد درخواستی یافت نشد."


class ConflictError(APIError):
    status_code = status.HTTP_409_CONFLICT
    default_code = "CONFLICT"
    default_detail = "عملیات با وضعیت فعلی سازگار نیست."


class RateLimitExceeded(APIError):
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    default_code = "RATE_LIMITED"
    default_detail = "تعداد درخواست‌ها بیش از حد مجاز است. لطفاً چند لحظه بعد دوباره تلاش کنید."

    def __init__(self, retry_after=None, detail=None, details=None):
        self.retry_after = retry_after
        super().__init__(detail=detail, details=details)


class InvalidOTP(APIError):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "INVALID_OTP"
    default_detail = "کد تایید نامعتبر یا منقضی شده است."


class IdempotencyKeyRequired(APIError):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "IDEMPOTENCY_KEY_REQUIRED"
    default_detail = "هدر Idempotency-Key الزامی است."


class IdempotencyConflict(APIError):
    status_code = status.HTTP_409_CONFLICT
    default_code = "IDEMPOTENCY_CONFLICT"
    default_detail = "کلید Idempotency-Key با درخواست قبلی هم‌خوانی ندارد."


class IdempotencyInProgress(APIError):
    status_code = status.HTTP_409_CONFLICT
    default_code = "IDEMPOTENCY_IN_PROGRESS"
    default_detail = "درخواست با این Idempotency-Key در حال پردازش است."


class SMSServiceUnavailable(APIError):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_code = "SMS_SERVICE_UNAVAILABLE"
    default_detail = "ارسال پیامک با خطا مواجه شد. لطفاً دوباره تلاش کنید."


class PriceChanged(ConflictError):
    default_code = "PRICE_CHANGED"
    default_detail = (
        "قیمت برخی اقلام سبد خرید تغییر کرده است. لطفاً تغییرات را تأیید کنید "
        "و مجدداً ثبت سفارش را انجام دهید."
    )


class CheckoutLocked(ConflictError):
    default_code = "CHECKOUT_LOCKED"
    default_detail = "امکان ثبت سفارش وجود ندارد؛ ابتدا موارد مسدودکننده را برطرف کنید."


class InvalidStateTransition(ConflictError):
    default_code = "INVALID_STATE_TRANSITION"
    default_detail = "تغییر وضعیت درخواستی در وضعیت فعلی مجاز نیست."


class PaymentGatewayError(APIError):
    status_code = status.HTTP_502_BAD_GATEWAY
    default_code = "PAYMENT_GATEWAY_ERROR"
    default_detail = "ارتباط با درگاه پرداخت با خطا مواجه شد. لطفاً دوباره تلاش کنید."


class StorageServiceUnavailable(APIError):
    status_code = status.HTTP_502_BAD_GATEWAY
    default_code = "STORAGE_UNAVAILABLE"
    default_detail = "ذخیره‌سازی فایل با خطا مواجه شد. لطفاً دوباره تلاش کنید."
