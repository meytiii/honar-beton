import logging

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404
from rest_framework import status
from rest_framework.exceptions import (
    APIException,
    AuthenticationFailed,
    MethodNotAllowed,
    NotAuthenticated,
    NotFound,
    ParseError,
    PermissionDenied,
    Throttled,
    UnsupportedMediaType,
    ValidationError as DRFValidationError,
)
from rest_framework.response import Response
from rest_framework.views import exception_handler

from .exceptions import APIError

logger = logging.getLogger(__name__)

STATUS_MESSAGES = {
    status.HTTP_400_BAD_REQUEST: "داده‌های ارسالی نامعتبر است.",
    status.HTTP_401_UNAUTHORIZED: "احراز هویت ناموفق بود.",
    status.HTTP_403_FORBIDDEN: "شما مجوز انجام این عملیات را ندارید.",
    status.HTTP_404_NOT_FOUND: "مورد درخواستی یافت نشد.",
    status.HTTP_405_METHOD_NOT_ALLOWED: "این روش درخواست پشتیبانی نمی‌شود.",
    status.HTTP_409_CONFLICT: "عملیات با وضعیت فعلی سازگار نیست.",
    status.HTTP_415_UNSUPPORTED_MEDIA_TYPE: "نوع محتوای درخواست پشتیبانی نمی‌شود.",
    status.HTTP_429_TOO_MANY_REQUESTS: "تعداد درخواست‌ها بیش از حد مجاز است.",
    status.HTTP_503_SERVICE_UNAVAILABLE: "سرویس موقتاً در دسترس نیست.",
    status.HTTP_500_INTERNAL_SERVER_ERROR: "خطای داخلی سرور رخ داد.",
}


def _plain_details(detail):
    if isinstance(detail, dict):
        return {str(key): _plain_details(value) for key, value in detail.items()}
    if isinstance(detail, (list, tuple)):
        return [_plain_details(value) for value in detail]
    if detail is None or isinstance(detail, (str, int, float, bool)):
        return detail
    return str(detail)


def _error_response(code, message, details=None, status_code=400, headers=None):
    payload = {
        "error": {
            "code": code,
            "message": message,
            "details": _plain_details(details) if details else {},
        }
    }
    return Response(payload, status=status_code, headers=headers or {})


def api_exception_handler(exc, context):
    headers = {}

    if isinstance(exc, APIError):
        if getattr(exc, "retry_after", None) is not None:
            headers["Retry-After"] = str(max(1, int(exc.retry_after)))
        return _error_response(
            code=exc.default_code,
            message=str(exc.detail),
            details=exc.details,
            status_code=exc.status_code,
            headers=headers,
        )

    if isinstance(exc, DRFValidationError):
        return _error_response(
            code="VALIDATION_ERROR",
            message=STATUS_MESSAGES[status.HTTP_400_BAD_REQUEST],
            details=exc.detail,
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    if isinstance(exc, DjangoValidationError):
        return _error_response(
            code="VALIDATION_ERROR",
            message=STATUS_MESSAGES[status.HTTP_400_BAD_REQUEST],
            details=getattr(exc, "message_dict", None) or exc.messages,
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    if isinstance(exc, (NotAuthenticated, AuthenticationFailed)):
        auth_header = getattr(exc, "auth_header", None)
        if auth_header:
            headers["WWW-Authenticate"] = auth_header
        return _error_response(
            code="AUTHENTICATION_FAILED",
            message=STATUS_MESSAGES[status.HTTP_401_UNAUTHORIZED],
            status_code=status.HTTP_401_UNAUTHORIZED,
            headers=headers,
        )

    if isinstance(exc, (PermissionDenied, DjangoPermissionDenied)):
        return _error_response(
            code="PERMISSION_DENIED",
            message=STATUS_MESSAGES[status.HTTP_403_FORBIDDEN],
            status_code=status.HTTP_403_FORBIDDEN,
        )

    if isinstance(exc, (NotFound, Http404)):
        return _error_response(
            code="NOT_FOUND",
            message=STATUS_MESSAGES[status.HTTP_404_NOT_FOUND],
            status_code=status.HTTP_404_NOT_FOUND,
        )

    if isinstance(exc, MethodNotAllowed):
        return _error_response(
            code="METHOD_NOT_ALLOWED",
            message=STATUS_MESSAGES[status.HTTP_405_METHOD_NOT_ALLOWED],
            status_code=status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    if isinstance(exc, ParseError):
        return _error_response(
            code="VALIDATION_ERROR",
            message=STATUS_MESSAGES[status.HTTP_400_BAD_REQUEST],
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    if isinstance(exc, UnsupportedMediaType):
        return _error_response(
            code="UNSUPPORTED_MEDIA_TYPE",
            message=STATUS_MESSAGES[status.HTTP_415_UNSUPPORTED_MEDIA_TYPE],
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        )

    if isinstance(exc, Throttled):
        wait = getattr(exc, "wait", None)
        if wait is not None:
            headers["Retry-After"] = str(max(1, int(wait)))
        return _error_response(
            code="RATE_LIMITED",
            message=STATUS_MESSAGES[status.HTTP_429_TOO_MANY_REQUESTS],
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            headers=headers,
        )

    response = exception_handler(exc, context)
    if response is not None:
        if isinstance(exc, APIException):
            code = str(getattr(exc, "default_code", "API_ERROR")).upper().replace("-", "_")
            headers.update({key: value for key, value in response.headers.items() if key != "Content-Type"})
            return _error_response(
                code=code,
                message=STATUS_MESSAGES.get(
                    response.status_code,
                    "خطایی در پردازش درخواست رخ داد.",
                ),
                details=response.data,
                status_code=response.status_code,
                headers=headers,
            )
        return response

    logger.exception("Unhandled API exception", exc_info=exc)
    return _error_response(
        code="INTERNAL_SERVER_ERROR",
        message=STATUS_MESSAGES[status.HTTP_500_INTERNAL_SERVER_ERROR],
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
