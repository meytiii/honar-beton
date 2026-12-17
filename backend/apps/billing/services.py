import datetime
import uuid
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.db.models import BigIntegerField, Count, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone

from apps.accounts.services import get_client_ip, record_audit_log
from apps.core import storage
from apps.core.exceptions import (
    ConflictError,
    InvalidStateTransition,
    NotFoundError,
    StorageServiceUnavailable,
    ValidationError,
)
from apps.notifications.services import dispatch_user_notification
from apps.orders import selectors as order_selectors
from apps.orders import services as order_services
from apps.orders.models import Order

from .contract import render_contract
from .gateways import get_payment_gateway
from .models import ContractSnapshot, PaymentRecord

STATUS_ALIASES = {"CLEARED": PaymentRecord.Status.VERIFIED}


def _zero():
    return Value(0, output_field=BigIntegerField())


def normalize_payment_status(value):
    raw = str(value or "").strip().upper()
    return STATUS_ALIASES.get(raw, raw)


def _audit(*, actor, action, entity_id, before, after, request=None):
    record_audit_log(
        actor=actor,
        action=action,
        entity_type="PaymentRecord",
        entity_id=entity_id,
        changes={"before": before, "after": after},
        ip_address=get_client_ip(request),
    )


def _order_financial_snapshot(order):
    return {
        "order_number": order.order_number,
        "status": order.status,
        "items_subtotal": int(order.items_subtotal),
        "shipping_cost": int(order.shipping_cost),
        "total_amount": int(order.total_amount),
        "deposit_amount": int(order.deposit_amount),
        "paid_amount": int(order.paid_amount),
        "remaining_balance": int(order.remaining_balance),
    }


def _payment_snapshot(payment):
    return {
        "id": str(payment.id),
        "order": str(payment.order_id),
        "payment_type": payment.payment_type,
        "status": payment.status,
        "amount": int(payment.amount),
        "gateway_name": payment.gateway_name,
        "gateway_authority": payment.gateway_authority,
        "reference_number": payment.reference_number,
        "check_due_date": (
            payment.check_due_date.isoformat() if payment.check_due_date else None
        ),
        "attachment_key": payment.attachment_key,
        "recorded_by": (
            str(payment.recorded_by_id) if payment.recorded_by_id else None
        ),
        "notes": payment.notes,
        "paid_at": payment.paid_at.isoformat() if payment.paid_at else None,
    }


def _sync_order_totals(order):
    verified_total = (
        PaymentRecord.objects.filter(
            order=order, status=PaymentRecord.Status.VERIFIED
        ).aggregate(total=Sum("amount"))["total"]
        or 0
    )
    order.paid_amount = int(verified_total)
    order.remaining_balance = int(order.total_amount) - order.paid_amount
    return order


# ---------------------------------------------------------------------------
# Contract
# ---------------------------------------------------------------------------


def accept_contract(*, user, order_number, request=None):
    with transaction.atomic():
        order = (
            Order.objects.select_for_update()
            .filter(order_number=order_number, user=user)
            .first()
        )
        if order is None:
            raise NotFoundError(detail="سفارش مورد نظر یافت نشد.")
        if ContractSnapshot.objects.filter(order=order).exists():
            message = "قرارداد این سفارش قبلاً پذیرفته شده است."
            raise InvalidStateTransition(
                detail=message, details={"status": [message]}
            )
        if order.status != Order.Status.AWAITING_CONTRACT_ACCEPTANCE:
            message = "پذیرش قرارداد در وضعیت فعلی سفارش مجاز نیست."
            raise InvalidStateTransition(
                detail=message, details={"status": [message]}
            )
        order_services.ensure_order_ready_for_deposit(order)
        if not (user.full_name or "").strip():
            message = "برای تنظیم قرارداد، نام و نام خانوادگی خود را در پروفایل تکمیل کنید."
            raise ValidationError(detail=message, details={"profile": [message]})
        data, html = render_contract(order)
        contract = ContractSnapshot.objects.create(
            order=order,
            rendered_content_html=html,
            contract_data=data,
            contract_total_snapshot=int(order.total_amount),
            deposit_amount_snapshot=int(order.deposit_amount),
            accepted_by=user,
            accepted_at=timezone.now(),
            acceptor_ip=get_client_ip(request),
            acceptor_user_agent=(
                str(request.META.get("HTTP_USER_AGENT", "")) if request else ""
            ),
        )
        order.status = Order.Status.AWAITING_DEPOSIT_PAYMENT
        order.save(update_fields=["status", "updated_at"])
        return contract


def get_user_contract(*, user, order_number):
    order = order_selectors.get_user_order(user, order_number)
    contract = ContractSnapshot.objects.filter(order=order).first()
    if contract is None:
        raise NotFoundError(detail="قرارداد این سفارش هنوز پذیرفته نشده است.")
    return contract


def export_contract_url(contract):
    key = f"contracts/{contract.order.order_number}/{contract.id}.html"
    try:
        storage.upload_private_file(
            key,
            contract.rendered_content_html,
            content_type="text/html; charset=utf-8",
        )
        url = storage.generate_private_url(key)
    except Exception as exc:
        raise StorageServiceUnavailable() from exc
    return {
        "url": url,
        "expires_in": int(settings.S3_PRIVATE_URL_EXPIRY_SECONDS),
        "file_key": key,
    }


# ---------------------------------------------------------------------------
# Online 5% deposit
# ---------------------------------------------------------------------------


def initiate_deposit_payment(
    *, user, order_number, callback_url=None, request=None
):
    with transaction.atomic():
        order = (
            Order.objects.select_for_update()
            .filter(order_number=order_number, user=user)
            .first()
        )
        if order is None:
            raise NotFoundError(detail="سفارش مورد نظر یافت نشد.")
        if order.status != Order.Status.AWAITING_DEPOSIT_PAYMENT:
            message = (
                "پرداخت بیعانه تنها پس از پذیرش قرارداد و در وضعیت انتظار پرداخت بیعانه مجاز است."
            )
            raise InvalidStateTransition(
                detail=message, details={"status": [message]}
            )
        order_services.ensure_order_ready_for_deposit(order)
        contract = ContractSnapshot.objects.filter(order=order).first()
        if contract is None:
            message = "ابتدا باید قرارداد سفارش پذیرفته شود."
            raise InvalidStateTransition(
                detail=message, details={"contract": [message]}
            )
        if int(order.total_amount) != int(contract.contract_total_snapshot):
            raise ConflictError(
                detail="مبلغ سفارش با قرارداد پذیرفته‌شده هم‌خوانی ندارد."
            )
        amount = int(contract.deposit_amount_snapshot)
        if amount <= 0:
            raise ValidationError(
                detail="مبلغ بیعانه نامعتبر است.",
                details={"amount": ["مبلغ بیعانه نامعتبر است."]},
            )
        gateway = get_payment_gateway()
        existing = (
            PaymentRecord.objects.select_for_update()
            .filter(
                order=order,
                payment_type=PaymentRecord.PaymentType.ONLINE_DEPOSIT,
                status=PaymentRecord.Status.PENDING,
            )
            .order_by("-created_at", "id")
            .first()
        )
        if existing is not None and existing.gateway_authority:
            redirect_url = gateway.build_redirect_url(existing.gateway_authority)
            return {
                "payment": existing,
                "redirect_url": redirect_url,
                "created": False,
            }
        initiation = gateway.request_payment(
            amount_toman=amount,
            callback_url=callback_url,
            description=f"بیعانه ۵٪ قرارداد سفارش {order.order_number}",
            mobile=user.phone_number,
        )
        payment = PaymentRecord.objects.create(
            order=order,
            payment_type=PaymentRecord.PaymentType.ONLINE_DEPOSIT,
            status=PaymentRecord.Status.PENDING,
            amount=amount,
            gateway_name=gateway.name,
            gateway_authority=initiation.authority,
            recorded_by=None,
            paid_at=None,
        )
        return {
            "payment": payment,
            "redirect_url": initiation.redirect_url,
            "created": True,
        }


def _callback_result(payment, order, *, success, already):
    return {
        "success": success,
        "already_processed": already,
        "already_verified": bool(success and already),
        "payment_id": str(payment.id),
        "payment_status": payment.status,
        "authority": payment.gateway_authority,
        "reference_number": payment.reference_number,
        "amount": int(payment.amount),
        "order_number": order.order_number,
        "order_status": order.status,
        "paid_amount": int(order.paid_amount),
        "remaining_balance": int(order.remaining_balance),
    }


def handle_gateway_callback(*, authority, status=None, request=None):
    authority = str(authority or "").strip()
    if not authority:
        raise ValidationError(
            detail="شناسه تراکنش درگاه الزامی است.",
            details={"authority": ["شناسه تراکنش درگاه الزامی است."]},
        )
    gateway_status = (
        str(status).strip().upper() if status is not None else None
    )
    stub = (
        PaymentRecord.objects.filter(gateway_authority=authority)
        .only("id", "order_id", "payment_type")
        .first()
    )
    if (
        stub is None
        or stub.payment_type != PaymentRecord.PaymentType.ONLINE_DEPOSIT
    ):
        raise NotFoundError(detail="تراکنش پرداخت یافت نشد.")

    notification = None
    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=stub.order_id)
        payment = PaymentRecord.objects.select_for_update().get(pk=stub.id)
        if payment.status == PaymentRecord.Status.VERIFIED:
            result = _callback_result(payment, order, success=True, already=True)
        elif payment.status in (
            PaymentRecord.Status.FAILED,
            PaymentRecord.Status.BOUNCED,
        ):
            result = _callback_result(payment, order, success=False, already=True)
        elif gateway_status is not None and gateway_status != "OK":
            payment.status = PaymentRecord.Status.FAILED
            payment.save(update_fields=["status", "updated_at"])
            result = _callback_result(payment, order, success=False, already=False)
        else:
            gateway = get_payment_gateway()
            verification = gateway.verify_payment(
                amount_toman=payment.amount, authority=authority
            )
            if verification.success:
                payment.status = PaymentRecord.Status.VERIFIED
                payment.reference_number = verification.reference_number
                payment.paid_at = timezone.now()
                payment.save(
                    update_fields=[
                        "status",
                        "reference_number",
                        "paid_at",
                        "updated_at",
                    ]
                )
                _sync_order_totals(order)
                if order.status == Order.Status.AWAITING_DEPOSIT_PAYMENT:
                    order.status = Order.Status.DEPOSIT_PAID_IN_PROGRESS
                order.save(
                    update_fields=[
                        "paid_amount",
                        "remaining_balance",
                        "status",
                        "updated_at",
                    ]
                )
                result = _callback_result(
                    payment, order, success=True, already=False
                )
                notification = (
                    order.user_id,
                    order.order_number,
                    int(payment.amount),
                    str(payment.id),
                )
            else:
                payment.status = PaymentRecord.Status.FAILED
                payment.save(update_fields=["status", "updated_at"])
                result = _callback_result(
                    payment, order, success=False, already=False
                )

    if notification is not None:
        user_id, order_number, amount, payment_id = notification
        dispatch_user_notification(
            user_id,
            title="پرداخت بیعانه تأیید شد",
            message=(
                f"بیعانه سفارش {order_number} به مبلغ {amount:,} تومان "
                "با موفقیت پرداخت و تأیید شد."
            ),
            sms_text=(
                f"هنر بتن: پرداخت بیعانه سفارش {order_number} به مبلغ "
                f"{amount:,} تومان تأیید شد."
            ),
            payload={
                "type": "deposit_verified",
                "order_number": order_number,
                "payment_id": payment_id,
                "amount": amount,
            },
        )
    return result


# ---------------------------------------------------------------------------
# Manual payment ledger
# ---------------------------------------------------------------------------


def _clean_optional_text(value, field, max_length=None):
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    if max_length is not None and len(text) > max_length:
        message = f"طول {field} نباید بیشتر از {max_length} کاراکتر باشد."
        raise ValidationError(detail=message, details={field: [message]})
    return text


def _validate_check_due_date(payment_type, check_due_date):
    if payment_type == PaymentRecord.PaymentType.MANUAL_CHECK:
        if check_due_date is None:
            message = "تاریخ سررسید چک الزامی است."
            raise ValidationError(
                detail=message, details={"check_due_date": [message]}
            )
        if isinstance(check_due_date, datetime.datetime):
            return check_due_date.date()
        if not isinstance(check_due_date, datetime.date):
            message = "تاریخ سررسید چک معتبر نیست."
            raise ValidationError(
                detail=message, details={"check_due_date": [message]}
            )
        return check_due_date
    if check_due_date is not None:
        message = "تاریخ سررسید فقط برای پرداخت چک مجاز است."
        raise ValidationError(detail=message, details={"check_due_date": [message]})
    return None


def _validate_attachment_file(attachment):
    content = attachment.read()
    max_size = int(settings.PAYMENT_ATTACHMENT_MAX_SIZE)
    if len(content) > max_size:
        message = "حجم فایل پیوست بیش از حد مجاز است."
        raise ValidationError(detail=message, details={"attachment": [message]})
    filename = Path(getattr(attachment, "name", "attachment")).name or "attachment"
    content_type = getattr(attachment, "content_type", None) or "application/octet-stream"
    return content, filename, content_type


def record_manual_payment(
    *,
    actor,
    order,
    payment_type,
    amount,
    paid_at=None,
    reference_number=None,
    check_due_date=None,
    status=None,
    notes=None,
    attachment=None,
    request=None,
):
    payment_type = str(payment_type or "").strip().upper()
    if payment_type not in PaymentRecord.MANUAL_TYPES:
        message = "نوع پرداخت دستی نامعتبر است."
        raise ValidationError(
            detail=message, details={"payment_type": [message]}
        )
    if isinstance(amount, bool):
        amount = None
    try:
        amount_int = int(amount)
        if Decimal(str(amount)) != Decimal(amount_int):
            raise ValueError
    except (TypeError, ValueError) as exc:
        message = "مبلغ پرداخت باید عدد صحیح مثبت به تومان باشد."
        raise ValidationError(detail=message, details={"amount": [message]}) from exc
    if amount_int <= 0:
        message = "مبلغ پرداخت باید بزرگ‌تر از صفر باشد."
        raise ValidationError(detail=message, details={"amount": [message]})

    if status is None:
        initial_status = (
            PaymentRecord.Status.VERIFIED
            if payment_type
            in (
                PaymentRecord.PaymentType.MANUAL_CASH,
                PaymentRecord.PaymentType.MANUAL_BANK_TRANSFER,
            )
            else PaymentRecord.Status.PENDING
        )
    else:
        initial_status = normalize_payment_status(status)
        if initial_status not in (
            PaymentRecord.Status.PENDING,
            PaymentRecord.Status.VERIFIED,
        ):
            message = "وضعیت اولیه پرداخت دستی باید PENDING یا VERIFIED باشد."
            raise ValidationError(detail=message, details={"status": [message]})

    normalized_due_date = _validate_check_due_date(payment_type, check_due_date)
    reference = _clean_optional_text(reference_number, "reference_number", 150)
    notes_text = _clean_optional_text(notes, "notes")
    if paid_at is None:
        paid_at_value = timezone.now()
    elif isinstance(paid_at, datetime.datetime):
        paid_at_value = paid_at
    else:
        message = "تاریخ پرداخت معتبر نیست."
        raise ValidationError(detail=message, details={"paid_at": [message]})

    attachment_payload = None
    if attachment is not None:
        attachment_payload = _validate_attachment_file(attachment)

    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=order.pk)
        if order.status != Order.Status.DEPOSIT_PAID_IN_PROGRESS:
            message = (
                "ثبت پرداخت دستی تنها پس از پرداخت بیعانه و در وضعیت در حال انجام مجاز است."
            )
            raise InvalidStateTransition(
                detail=message, details={"status": [message]}
            )
        attachment_key = None
        if attachment_payload is not None:
            content, filename, content_type = attachment_payload
            attachment_key = (
                f"payments/{order.order_number}/{uuid.uuid4().hex}_{filename}"
            )
            try:
                storage.upload_private_file(
                    attachment_key, content, content_type=content_type
                )
            except Exception as exc:
                raise StorageServiceUnavailable() from exc
        before = {"order": _order_financial_snapshot(order)}
        payment = PaymentRecord.objects.create(
            order=order,
            payment_type=payment_type,
            status=initial_status,
            amount=amount_int,
            reference_number=reference,
            check_due_date=normalized_due_date,
            attachment_key=attachment_key,
            recorded_by=actor,
            notes=notes_text,
            paid_at=paid_at_value,
        )
        _sync_order_totals(order)
        order.save(update_fields=["paid_amount", "remaining_balance", "updated_at"])
        after = {
            "order": _order_financial_snapshot(order),
            "payment": _payment_snapshot(payment),
        }
        _audit(
            actor=actor,
            action="payment.record_manual",
            entity_id=payment.id,
            before=before,
            after=after,
            request=request,
        )
        return payment


def update_payment_status(*, actor, payment_id, status, request=None):
    target = normalize_payment_status(status)
    if target not in (
        PaymentRecord.Status.PENDING,
        PaymentRecord.Status.VERIFIED,
        PaymentRecord.Status.BOUNCED,
    ):
        message = "وضعیت پرداخت باید PENDING، VERIFIED (یا CLEARED) یا BOUNCED باشد."
        raise ValidationError(detail=message, details={"status": [message]})
    stub = (
        PaymentRecord.objects.filter(pk=payment_id)
        .only("id", "order_id", "payment_type")
        .first()
    )
    if stub is None:
        raise NotFoundError(detail="پرداخت مورد نظر یافت نشد.")
    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=stub.order_id)
        payment = PaymentRecord.objects.select_for_update().get(pk=stub.id)
        if payment.payment_type not in PaymentRecord.MANUAL_TYPES:
            message = "وضعیت پرداخت‌های آنلاین فقط از طریق درگاه قابل تغییر است."
            raise ValidationError(detail=message, details={"payment_type": [message]})
        if payment.status == target:
            return payment
        before = {
            "order": _order_financial_snapshot(order),
            "payment": _payment_snapshot(payment),
        }
        payment.status = target
        if target == PaymentRecord.Status.VERIFIED and payment.paid_at is None:
            payment.paid_at = timezone.now()
        payment.save(update_fields=["status", "paid_at", "updated_at"])
        _sync_order_totals(order)
        order.save(update_fields=["paid_amount", "remaining_balance", "updated_at"])
        after = {
            "order": _order_financial_snapshot(order),
            "payment": _payment_snapshot(payment),
        }
        _audit(
            actor=actor,
            action="payment.update_status",
            entity_id=payment.id,
            before=before,
            after=after,
            request=request,
        )
        return payment


def issue_payment_receipt_url(*, user, payment_id):
    payment = (
        PaymentRecord.objects.select_related("order")
        .filter(pk=payment_id)
        .first()
    )
    if payment is None:
        raise NotFoundError(detail="پرداخت مورد نظر یافت نشد.")
    if payment.order.user_id != user.id:
        if not (user.is_staff and user.has_admin_permission("orders.view")):
            raise NotFoundError(detail="پرداخت مورد نظر یافت نشد.")
    if not payment.attachment_key:
        raise NotFoundError(detail="این پرداخت فایل پیوست ندارد.")
    try:
        url = storage.generate_private_url(payment.attachment_key)
    except Exception as exc:
        raise StorageServiceUnavailable() from exc
    return {
        "payment_id": str(payment.id),
        "url": url,
        "expires_in": int(settings.S3_PRIVATE_URL_EXPIRY_SECONDS),
    }


def build_financial_overview():
    active_orders = Order.objects.exclude(status=Order.Status.CANCELLED)
    order_summary = active_orders.aggregate(
        count=Count("id"),
        total_contract_amount=Coalesce(Sum("total_amount"), _zero()),
        total_paid_amount=Coalesce(Sum("paid_amount"), _zero()),
        total_remaining_balance=Coalesce(Sum("remaining_balance"), _zero()),
    )
    cancelled_count = Order.objects.filter(status=Order.Status.CANCELLED).count()
    payment_summary = PaymentRecord.objects.aggregate(
        verified_total=Coalesce(
            Sum("amount", filter=Q(status=PaymentRecord.Status.VERIFIED)),
            _zero(),
        ),
        pending_total=Coalesce(
            Sum("amount", filter=Q(status=PaymentRecord.Status.PENDING)),
            _zero(),
        ),
        bounced_total=Coalesce(
            Sum("amount", filter=Q(status=PaymentRecord.Status.BOUNCED)),
            _zero(),
        ),
        failed_total=Coalesce(
            Sum("amount", filter=Q(status=PaymentRecord.Status.FAILED)),
            _zero(),
        ),
    )
    by_type = list(
        PaymentRecord.objects.values("payment_type")
        .annotate(
            count=Count("id"),
            total_amount=Coalesce(Sum("amount"), _zero()),
            verified_amount=Coalesce(
                Sum("amount", filter=Q(status=PaymentRecord.Status.VERIFIED)),
                _zero(),
            ),
        )
        .order_by("payment_type")
    )
    by_status = list(
        PaymentRecord.objects.values("status")
        .annotate(
            count=Count("id"),
            total_amount=Coalesce(Sum("amount"), _zero()),
        )
        .order_by("status")
    )
    return {
        "orders": {
            "count": int(order_summary["count"] or 0),
            "cancelled_count": int(cancelled_count),
            "total_contract_amount": int(order_summary["total_contract_amount"] or 0),
            "total_paid_amount": int(order_summary["total_paid_amount"] or 0),
            "total_remaining_balance": int(
                order_summary["total_remaining_balance"] or 0
            ),
        },
        "payments": {
            "verified_total": int(payment_summary["verified_total"] or 0),
            "pending_total": int(payment_summary["pending_total"] or 0),
            "bounced_total": int(payment_summary["bounced_total"] or 0),
            "failed_total": int(payment_summary["failed_total"] or 0),
            "by_type": by_type,
            "by_status": by_status,
        },
    }
