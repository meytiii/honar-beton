import hashlib
import hmac
import ipaddress
import json
import logging
import math
import secrets
import time

from django.conf import settings
from django.core.cache import cache
from django.core.serializers.json import DjangoJSONEncoder
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.exceptions import (
    AuthenticationError,
    ConflictError,
    InvalidOTP,
    RateLimitExceeded,
    SMSServiceUnavailable,
    ValidationError,
)

from . import sms
from .models import AdminRole, AuditLog, User
from .phone import normalize_phone

logger = logging.getLogger(__name__)


def _otp_hash(phone_number, code):
    message = f"{phone_number}:{code}".encode()
    return hmac.new(settings.SECRET_KEY.encode(), message, hashlib.sha256).hexdigest()


def request_otp(phone_number, provider=None):
    phone = normalize_phone(phone_number)
    now = time.time()
    rate_key = f"otp:rate:{phone}"
    if not cache.add(rate_key, now, timeout=settings.OTP_RATE_LIMIT_SECONDS):
        started = cache.get(rate_key)
        elapsed = now - started if started is not None else 0
        retry_after = max(1, math.ceil(settings.OTP_RATE_LIMIT_SECONDS - elapsed))
        raise RateLimitExceeded(retry_after=retry_after)

    code = f"{secrets.randbelow(10 ** settings.OTP_CODE_LENGTH):0{settings.OTP_CODE_LENGTH}d}"
    code_key = f"otp:code:{phone}"
    cache.set(
        code_key,
        {
            "code_hash": _otp_hash(phone, code),
            "attempts": 0,
            "expires_at": now + settings.OTP_TTL_SECONDS,
        },
        timeout=settings.OTP_TTL_SECONDS,
    )

    try:
        (provider or sms.get_sms_provider()).send_otp(phone, code)
    except Exception as exc:
        cache.delete(rate_key)
        cache.delete(code_key)
        if not isinstance(exc, sms.SMSDeliveryError):
            logger.exception("Unexpected SMS provider failure for %s", phone)
        raise SMSServiceUnavailable() from exc


def verify_otp(phone_number, code):
    phone = normalize_phone(phone_number)
    now = time.time()
    code_key = f"otp:code:{phone}"
    state = cache.get(code_key)
    if not isinstance(state, dict):
        raise InvalidOTP()

    expires_at = float(state.get("expires_at", 0))
    if expires_at <= now:
        cache.delete(code_key)
        raise InvalidOTP()

    stored_hash = str(state.get("code_hash", ""))
    candidate_hash = _otp_hash(phone, str(code).strip())
    if not hmac.compare_digest(stored_hash, candidate_hash):
        attempts = int(state.get("attempts", 0)) + 1
        remaining = max(0, settings.OTP_MAX_VERIFY_ATTEMPTS - attempts)
        if remaining <= 0:
            cache.delete(code_key)
        else:
            state["attempts"] = attempts
            cache.set(code_key, state, timeout=max(1, math.ceil(expires_at - now)))
        raise InvalidOTP(details={"remaining_attempts": remaining})

    cache.delete(code_key)
    user, _ = User.objects.get_or_create(phone_number=phone, defaults={"is_active": True})
    if not user.is_active:
        raise AuthenticationError(detail="حساب کاربری شما غیرفعال است.")

    refresh = RefreshToken.for_user(user)
    return user, str(refresh.access_token), str(refresh)


def get_client_ip(request):
    if request is None:
        return None
    django_request = getattr(request, "_request", request)
    forwarded_for = django_request.META.get("HTTP_X_FORWARDED_FOR")
    raw_ip = (
        forwarded_for.split(",")[0].strip()
        if forwarded_for
        else django_request.META.get("REMOTE_ADDR")
    )
    if not raw_ip:
        return None
    try:
        return str(ipaddress.ip_address(raw_ip))
    except ValueError:
        return None


def record_audit_log(*, actor, action, entity_type, entity_id, changes, ip_address=None):
    serializable_changes = json.loads(json.dumps(changes, cls=DjangoJSONEncoder))
    return AuditLog.objects.create(
        actor=actor,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        changes=serializable_changes,
        ip_address=ip_address,
    )


def _role_snapshot(role):
    return {
        "id": str(role.id),
        "name": role.name,
        "permissions": list(role.permissions or []),
    }


@transaction.atomic
def create_role(*, actor, name, permissions, request=None):
    try:
        with transaction.atomic():
            role = AdminRole.objects.create(name=name, permissions=permissions)
    except IntegrityError as exc:
        raise ValidationError(
            detail="نقشی با این نام از قبل وجود دارد.",
            details={"name": ["نقشی با این نام از قبل وجود دارد."]},
        ) from exc
    record_audit_log(
        actor=actor,
        action="role.create",
        entity_type="AdminRole",
        entity_id=role.id,
        changes={"before": {}, "after": _role_snapshot(role)},
        ip_address=get_client_ip(request),
    )
    return role


@transaction.atomic
def update_role(*, actor, role, name=None, permissions=None, request=None):
    role = AdminRole.objects.select_for_update().get(pk=role.pk)
    before = _role_snapshot(role)
    update_fields = []
    if name is not None:
        role.name = name
        update_fields.append("name")
    if permissions is not None:
        role.permissions = permissions
        update_fields.append("permissions")
    if not update_fields:
        return role

    try:
        with transaction.atomic():
            role.save(update_fields=[*update_fields, "updated_at"])
    except IntegrityError as exc:
        raise ValidationError(
            detail="نقشی با این نام از قبل وجود دارد.",
            details={"name": ["نقشی با این نام از قبل وجود دارد."]},
        ) from exc
    record_audit_log(
        actor=actor,
        action="role.update",
        entity_type="AdminRole",
        entity_id=role.id,
        changes={"before": before, "after": _role_snapshot(role)},
        ip_address=get_client_ip(request),
    )
    return role


@transaction.atomic
def delete_role(*, actor, role, request=None):
    role = AdminRole.objects.select_for_update().get(pk=role.pk)
    role_id = role.id
    before = _role_snapshot(role)
    try:
        role.delete()
    except ProtectedError as exc:
        raise ConflictError(
            detail="این نقش به کاربران اختصاص داده شده و قابل حذف نیست."
        ) from exc
    record_audit_log(
        actor=actor,
        action="role.delete",
        entity_type="AdminRole",
        entity_id=role_id,
        changes={"before": before, "after": {}},
        ip_address=get_client_ip(request),
    )


def _staff_snapshot(user):
    return {
        "id": str(user.id),
        "phone_number": user.phone_number,
        "full_name": user.full_name,
        "role_id": str(user.role_id) if user.role_id else None,
        "is_active": user.is_active,
        "is_staff": user.is_staff,
    }


@transaction.atomic
def create_staff(*, actor, phone_number, full_name=None, role=None, request=None):
    try:
        phone = normalize_phone(phone_number)
    except ValueError as exc:
        raise ValidationError(
            detail=str(exc),
            details={"phone_number": [str(exc)]},
        ) from exc

    if User.objects.filter(phone_number=phone).exists():
        raise ValidationError(
            detail="کاربری با این شماره موبایل از قبل وجود دارد.",
            details={"phone_number": ["کاربری با این شماره موبایل از قبل وجود دارد."]},
        )

    try:
        with transaction.atomic():
            user = User.objects.create_user(
                phone_number=phone,
                full_name=full_name,
                role=role,
                is_staff=True,
                is_active=True,
            )
    except IntegrityError as exc:
        raise ValidationError(
            detail="کاربری با این شماره موبایل از قبل وجود دارد.",
            details={"phone_number": ["کاربری با این شماره موبایل از قبل وجود دارد."]},
        ) from exc

    record_audit_log(
        actor=actor,
        action="staff.create",
        entity_type="User",
        entity_id=user.id,
        changes={"before": {}, "after": _staff_snapshot(user)},
        ip_address=get_client_ip(request),
    )
    return user


@transaction.atomic
def update_staff(*, actor, user, validated_data, request=None):
    user = User.objects.select_for_update().get(pk=user.pk)
    before = _staff_snapshot(user)
    update_fields = []
    for field in ("full_name", "role", "is_active"):
        if field in validated_data:
            setattr(user, field, validated_data[field])
            update_fields.append(field)
    if not update_fields:
        return user

    user.save(update_fields=update_fields)
    record_audit_log(
        actor=actor,
        action="staff.update",
        entity_type="User",
        entity_id=user.id,
        changes={"before": before, "after": _staff_snapshot(user)},
        ip_address=get_client_ip(request),
    )
    return user


@transaction.atomic
def deactivate_staff(*, actor, user, request=None):
    if user.pk == actor.pk:
        raise ConflictError(detail="نمی‌توانید حساب مدیریتی خود را غیرفعال کنید.")
    user = User.objects.select_for_update().get(pk=user.pk)
    if not user.is_active and not user.is_staff:
        return user
    before = _staff_snapshot(user)
    user.is_active = False
    user.is_staff = False
    user.save(update_fields=["is_active", "is_staff"])
    record_audit_log(
        actor=actor,
        action="staff.deactivate",
        entity_type="User",
        entity_id=user.id,
        changes={"before": before, "after": _staff_snapshot(user)},
        ip_address=get_client_ip(request),
    )
    return user
