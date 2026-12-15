import secrets
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.accounts.services import get_client_ip, record_audit_log
from apps.catalog import services as catalog_services
from apps.catalog.models import ProductVariant
from apps.core.exceptions import (
    ConflictError,
    InvalidStateTransition,
    NotFoundError,
    ValidationError,
)

from .models import QuoteRequest, QuoteRequestItem


def _generate_tracking_code():
    while True:
        code = f"QR-{secrets.randbelow(90000) + 10000}"
        if not QuoteRequest.objects.filter(tracking_code=code).exists():
            return code


def _item_snapshot(item):
    return {
        "id": str(item.id),
        "quote_request_id": str(item.quote_request_id),
        "variant_id": str(item.variant_id),
        "quantity": str(item.quantity),
        "status": item.status,
        "quoted_unit_price": item.quoted_unit_price,
        "admin_note": item.admin_note,
        "quoted_by_id": str(item.quoted_by_id) if item.quoted_by_id else None,
        "quoted_at": item.quoted_at.isoformat() if item.quoted_at else None,
        "expires_at": item.expires_at.isoformat() if item.expires_at else None,
    }


def _request_snapshot(quote_request):
    return {
        "id": str(quote_request.id),
        "tracking_code": quote_request.tracking_code,
        "user_id": str(quote_request.user_id),
        "status": quote_request.status,
        "customer_note": quote_request.customer_note,
    }


def _compute_request_status(items):
    if not items:
        return QuoteRequest.Status.PENDING
    statuses = [item.status for item in items]
    if all(status == QuoteRequestItem.Status.PENDING for status in statuses):
        return QuoteRequest.Status.PENDING
    if any(status == QuoteRequestItem.Status.PENDING for status in statuses):
        return QuoteRequest.Status.PARTIALLY_ANSWERED
    if any(status == QuoteRequestItem.Status.QUOTED for status in statuses):
        return QuoteRequest.Status.ANSWERED
    if any(status == QuoteRequestItem.Status.ACCEPTED for status in statuses):
        return QuoteRequest.Status.CLOSED
    if any(status == QuoteRequestItem.Status.EXPIRED for status in statuses):
        return QuoteRequest.Status.EXPIRED
    return QuoteRequest.Status.CLOSED


def _refresh_request_status(quote_request):
    items = list(
        QuoteRequestItem.objects.filter(quote_request=quote_request).order_by(
            "created_at", "id"
        )
    )
    new_status = _compute_request_status(items)
    if quote_request.status != new_status:
        quote_request.status = new_status
        quote_request.save(update_fields=["status", "updated_at"])
    return new_status


def _refresh_request_statuses(request_ids):
    if not request_ids:
        return
    requests = list(
        QuoteRequest.objects.select_for_update()
        .filter(pk__in=request_ids)
        .order_by("id")
    )
    for quote_request in requests:
        _refresh_request_status(quote_request)


def expire_overdue_quote_items(*, user_id=None, quote_item_ids=None):
    now = timezone.now()
    with transaction.atomic():
        queryset = QuoteRequestItem.objects.select_for_update().filter(
            status__in=[
                QuoteRequestItem.Status.QUOTED,
                QuoteRequestItem.Status.ACCEPTED,
            ],
            expires_at__isnull=False,
            expires_at__lte=now,
        )
        if user_id is not None:
            queryset = queryset.filter(
                quote_request_id__in=QuoteRequest.objects.filter(
                    user_id=user_id
                ).values("id")
            )
        if quote_item_ids is not None:
            queryset = queryset.filter(pk__in=quote_item_ids)
        items = list(queryset.order_by("id"))
        if not items:
            return 0
        request_ids = {item.quote_request_id for item in items}
        for item in items:
            item.status = QuoteRequestItem.Status.EXPIRED
            item.save(update_fields=["status", "updated_at"])
        _refresh_request_statuses(request_ids)
        return len(items)


def lock_and_expire_quote_items(quote_item_ids):
    if not quote_item_ids:
        return {}
    now = timezone.now()
    with transaction.atomic():
        items = {
            item.id: item
            for item in QuoteRequestItem.objects.select_for_update()
            .filter(pk__in=quote_item_ids)
            .order_by("id")
        }
        changed_requests = set()
        for item in items.values():
            if (
                item.status
                in (QuoteRequestItem.Status.QUOTED, QuoteRequestItem.Status.ACCEPTED)
                and item.expires_at is not None
                and item.expires_at <= now
            ):
                item.status = QuoteRequestItem.Status.EXPIRED
                item.save(update_fields=["status", "updated_at"])
                changed_requests.add(item.quote_request_id)
        if changed_requests:
            _refresh_request_statuses(changed_requests)
        return items


def submit_quote_request(*, user, items, customer_note=None, request=None):
    if not items:
        message = "حداقل یک آیتم برای استعلام قیمت الزامی است."
        raise ValidationError(detail=message, details={"items": [message]})

    variant_ids = [entry["variant"].id for entry in items]
    if len(set(variant_ids)) != len(variant_ids):
        message = "هر واریانت فقط یک بار می‌تواند در یک درخواست استعلام ثبت شود."
        raise ValidationError(detail=message, details={"items": [message]})

    note = customer_note.strip() if isinstance(customer_note, str) else None
    if not note:
        note = None

    with transaction.atomic():
        quote_request = QuoteRequest.objects.create(
            tracking_code=_generate_tracking_code(),
            user=user,
            status=QuoteRequest.Status.PENDING,
            customer_note=note,
        )
        created_items = []
        for index, entry in enumerate(items):
            variant = (
                ProductVariant.objects.select_related("product")
                .filter(pk=entry["variant"].pk)
                .first()
            )
            if variant is None or not variant.is_active or not variant.product.is_active:
                message = "محصول انتخاب‌شده در حال حاضر فعال نیست."
                raise ValidationError(
                    detail=message,
                    details={"items": {index: {"variant_id": [message]}}},
                )
            if variant.pricing_type != ProductVariant.PricingType.QUOTE:
                message = "ثبت استعلام قیمت فقط برای محصولات استعلامی امکان‌پذیر است."
                raise ValidationError(
                    detail=message,
                    details={"items": {index: {"variant_id": [message]}}},
                )
            try:
                effective_quantity, _ = catalog_services.calculate_effective_quantity(
                    variant, entry["quantity"]
                )
            except ValidationError as exc:
                raise ValidationError(
                    detail="مقدار درخواستی یکی از آیتم‌ها نامعتبر است.",
                    details={"items": {index: exc.details}},
                ) from exc
            item = QuoteRequestItem.objects.create(
                quote_request=quote_request,
                variant=variant,
                quantity=effective_quantity,
                status=QuoteRequestItem.Status.PENDING,
            )
            created_items.append(item)

        from apps.orders import services as order_services

        for item in created_items:
            order_services.add_pending_quote_item_to_cart(user, item)

        return quote_request


def respond_quote_item(
    *,
    actor,
    quote_request_id,
    item_id,
    quoted_unit_price,
    validity_hours=None,
    admin_note=None,
    request=None,
):
    if validity_hours is None:
        validity_hours = settings.DEFAULT_QUOTE_VALIDITY_HOURS
    try:
        price = int(quoted_unit_price)
    except (TypeError, ValueError) as exc:
        message = "قیمت استعلام باید عدد صحیح مثبت به تومان باشد."
        raise ValidationError(
            detail=message, details={"quoted_unit_price": [message]}
        ) from exc
    if isinstance(quoted_unit_price, bool) or price <= 0:
        message = "قیمت استعلام باید عدد صحیح مثبت به تومان باشد."
        raise ValidationError(
            detail=message, details={"quoted_unit_price": [message]}
        )
    try:
        hours = int(validity_hours)
    except (TypeError, ValueError) as exc:
        message = "مدت اعتبار باید عدد صحیح مثبت (ساعت) باشد."
        raise ValidationError(
            detail=message, details={"validity_hours": [message]}
        ) from exc
    if isinstance(validity_hours, bool) or hours < 1 or hours > 8760:
        message = "مدت اعتبار باید بین ۱ تا ۸۷۶۰ ساعت باشد."
        raise ValidationError(
            detail=message, details={"validity_hours": [message]}
        )

    note = admin_note.strip() if isinstance(admin_note, str) else admin_note
    if isinstance(note, str) and not note:
        note = None

    expired = False
    item = None
    quote_request = None
    with transaction.atomic():
        item = (
            QuoteRequestItem.objects.select_for_update()
            .filter(pk=item_id, quote_request_id=quote_request_id)
            .first()
        )
        if item is None:
            raise NotFoundError(detail="آیتم استعلام مورد نظر یافت نشد.")
        quote_request = QuoteRequest.objects.select_for_update().get(
            pk=quote_request_id
        )
        now = timezone.now()
        if item.status in (
            QuoteRequestItem.Status.ACCEPTED,
            QuoteRequestItem.Status.REJECTED,
        ):
            raise ConflictError(
                detail="درباره این آیتم قبلاً توسط مشتری تصمیم‌گیری شده است."
            )
        if item.status == QuoteRequestItem.Status.EXPIRED or (
            item.status == QuoteRequestItem.Status.QUOTED
            and item.expires_at is not None
            and item.expires_at <= now
        ):
            if item.status != QuoteRequestItem.Status.EXPIRED:
                item.status = QuoteRequestItem.Status.EXPIRED
                item.save(update_fields=["status", "updated_at"])
                _refresh_request_status(quote_request)
            expired = True
        else:
            before = _item_snapshot(item)
            item.status = QuoteRequestItem.Status.QUOTED
            item.quoted_unit_price = price
            item.admin_note = note
            item.quoted_by = actor
            item.quoted_at = now
            item.expires_at = now + timedelta(hours=hours)
            item.save()
            request_status = _refresh_request_status(quote_request)
            after = _item_snapshot(item)
            after["quote_request_status"] = request_status
            record_audit_log(
                actor=actor,
                action="quote_item.respond",
                entity_type="QuoteRequestItem",
                entity_id=item.id,
                changes={"before": before, "after": after},
                ip_address=get_client_ip(request),
            )
            variant = ProductVariant.objects.select_related("product").get(
                pk=item.variant_id
            )
            message = (
                f"برای استعلام {quote_request.tracking_code}، قیمت "
                f"«{variant.product.name} - {variant.variant_name}» اعلام شد."
            )
            from apps.notifications.services import dispatch_user_notification

            dispatch_user_notification(
                quote_request.user_id,
                title="پاسخ استعلام قیمت",
                message=message,
                sms_text=message,
                payload={
                    "type": "quote_responded",
                    "quote_request_id": str(quote_request.id),
                    "quote_item_id": str(item.id),
                    "tracking_code": quote_request.tracking_code,
                },
            )
    if expired:
        raise ConflictError(detail="مهلت این آیتم استعلام منقضی شده است.")
    return item


def decide_quote_item(*, user, quote_request_id, item_id, decision, request=None):
    normalized = str(decision).strip().upper()
    if normalized not in ("ACCEPT", "REJECT"):
        message = "تصمیم ارسالی باید ACCEPT یا REJECT باشد."
        raise ValidationError(detail=message, details={"decision": [message]})

    expired = False
    item = None
    with transaction.atomic():
        item = (
            QuoteRequestItem.objects.select_for_update()
            .filter(pk=item_id, quote_request_id=quote_request_id)
            .first()
        )
        if item is None:
            raise NotFoundError(detail="آیتم استعلام مورد نظر یافت نشد.")
        quote_request = (
            QuoteRequest.objects.select_for_update()
            .filter(pk=quote_request_id)
            .first()
        )
        if quote_request is None or quote_request.user_id != user.id:
            raise NotFoundError(detail="درخواست استعلام مورد نظر یافت نشد.")

        now = timezone.now()
        if item.status in (
            QuoteRequestItem.Status.QUOTED,
            QuoteRequestItem.Status.ACCEPTED,
        ) and (item.expires_at is not None and item.expires_at <= now):
            item.status = QuoteRequestItem.Status.EXPIRED
            item.save(update_fields=["status", "updated_at"])
            _refresh_request_status(quote_request)
            expired = True
        elif item.status == QuoteRequestItem.Status.EXPIRED:
            expired = True
        elif item.status in (
            QuoteRequestItem.Status.ACCEPTED,
            QuoteRequestItem.Status.REJECTED,
        ):
            raise ConflictError(
                detail="درباره این آیتم قبلاً تصمیم‌گیری شده است."
            )
        elif item.status == QuoteRequestItem.Status.PENDING:
            message = "هنوز قیمتی برای این آیتم ثبت نشده است."
            raise ValidationError(detail=message, details={"status": [message]})
        elif item.status != QuoteRequestItem.Status.QUOTED:
            raise InvalidStateTransition()

        if not expired:
            if item.quoted_unit_price is None:
                raise ConflictError(detail="قیمت این آیتم هنوز نهایی نشده است.")
            if normalized == "ACCEPT":
                item.status = QuoteRequestItem.Status.ACCEPTED
                item.save(update_fields=["status", "updated_at"])
                from apps.orders import services as order_services

                order_services.add_accepted_quote_item_to_cart(user, item)
            else:
                item.status = QuoteRequestItem.Status.REJECTED
                item.save(update_fields=["status", "updated_at"])
                from apps.orders import services as order_services

                order_services.remove_quote_item_from_cart(user, item)
            _refresh_request_status(quote_request)

    if expired:
        raise ConflictError(detail="مهلت قیمت این آیتم منقضی شده است.")
    return item
