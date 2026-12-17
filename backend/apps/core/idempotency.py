import hashlib

from django.conf import settings
from django.core.cache import cache
from drf_spectacular.utils import OpenApiParameter
from rest_framework.response import Response

from .exceptions import (
    IdempotencyConflict,
    IdempotencyInProgress,
    IdempotencyKeyRequired,
    ValidationError,
)

IDEMPOTENCY_HEADER = "Idempotency-Key"
MAX_KEY_LENGTH = 255
IDEMPOTENCY_KEY_HEADER = OpenApiParameter(
    name=IDEMPOTENCY_HEADER,
    type=str,
    location=OpenApiParameter.HEADER,
    required=True,
    description=(
        "Client-generated unique key for this mutation. Retrying with the same key "
        "and body replays the cached response for 24 hours."
    ),
)


def _actor_scope(request):
    user = getattr(request, "user", None)
    if user is not None and getattr(user, "is_authenticated", False):
        return f"user:{user.pk}"
    django_request = getattr(request, "_request", request)
    return f"ip:{django_request.META.get('REMOTE_ADDR', 'unknown')}"


def _request_fingerprint(request):
    django_request = getattr(request, "_request", request)
    query = django_request.META.get("QUERY_STRING", "")
    try:
        body = django_request.body
    except Exception:
        body = b""
    raw = f"{request.method.upper()}\n{request.path}\n{query}\n".encode() + body
    return hashlib.sha256(raw).hexdigest()


def _idempotency_key(request):
    key = request.headers.get(IDEMPOTENCY_HEADER, "").strip()
    if not key:
        raise IdempotencyKeyRequired()
    if len(key) > MAX_KEY_LENGTH:
        raise ValidationError(
            detail=f"طول {IDEMPOTENCY_HEADER} نباید بیشتر از {MAX_KEY_LENGTH} کاراکتر باشد."
        )
    return key


def _cache_keys(request, key):
    scope = _actor_scope(request)
    digest = hashlib.sha256(f"{scope}:{key}".encode()).hexdigest()
    record_key = f"idempotency:record:{digest}"
    return record_key, f"{record_key}:lock"


def _replay(record):
    return Response(
        data=record["data"],
        status=record["status"],
        headers={"Idempotent-Replayed": "true"},
    )


def run_idempotent(request, action):
    key = _idempotency_key(request)
    fingerprint = _request_fingerprint(request)
    record_key, lock_key = _cache_keys(request, key)

    record = cache.get(record_key)
    if record is not None:
        if record["fingerprint"] != fingerprint:
            raise IdempotencyConflict()
        return _replay(record)

    if not cache.add(lock_key, "1", timeout=settings.IDEMPOTENCY_LOCK_TIMEOUT_SECONDS):
        raise IdempotencyInProgress()

    try:
        record = cache.get(record_key)
        if record is not None:
            if record["fingerprint"] != fingerprint:
                raise IdempotencyConflict()
            return _replay(record)

        response = action()
        if 200 <= response.status_code < 300:
            cache.set(
                record_key,
                {
                    "fingerprint": fingerprint,
                    "status": response.status_code,
                    "data": response.data,
                },
                timeout=settings.IDEMPOTENCY_TTL_SECONDS,
            )
        return response
    finally:
        cache.delete(lock_key)


class IdempotentCreateMixin:
    """Apply Idempotency-Key protection to a DRF CreateAPIView."""

    def create(self, request, *args, **kwargs):
        create = super().create
        return run_idempotent(request, lambda: create(request, *args, **kwargs))
