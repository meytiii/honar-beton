import secrets
from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.accounts.services import get_client_ip, record_audit_log
from apps.catalog import services as catalog_services
from apps.catalog.models import Product, ProductVariant
from apps.core.exceptions import (
    CheckoutLocked,
    ConflictError,
    InvalidStateTransition,
    NotFoundError,
    PriceChanged,
    ValidationError,
)
from apps.quotes.models import QuoteRequestItem

from .models import (
    Cart,
    CartItem,
    Order,
    OrderItem,
    OrderRevisionLog,
)


def _audit(*, actor, action, entity_id, before, after, request=None):
    record_audit_log(
        actor=actor,
        action=action,
        entity_type="Order",
        entity_id=entity_id,
        changes={"before": before, "after": after},
        ip_address=get_client_ip(request),
    )


def _line_total(quantity, unit_price):
    if unit_price is None:
        return 0
    value = (Decimal(quantity) * Decimal(int(unit_price))).quantize(
        Decimal("1"), rounding=ROUND_HALF_UP
    )
    return int(value)


def _deposit_amount(total_amount):
    percentage = Decimal(str(getattr(settings, "DEPOSIT_PERCENTAGE", "5.00")))
    value = (Decimal(int(total_amount)) * percentage / Decimal("100")).quantize(
        Decimal("1"), rounding=ROUND_HALF_UP
    )
    return int(value)


def _recalculate_totals(order, *, update_deposit=True):
    subtotal = (
        OrderItem.objects.filter(order=order).aggregate(total=Sum("line_total"))[
            "total"
        ]
        or 0
    )
    order.items_subtotal = int(subtotal)
    order.total_amount = order.items_subtotal + order.shipping_cost
    if update_deposit:
        order.deposit_amount = _deposit_amount(order.total_amount)
    order.remaining_balance = order.total_amount - order.paid_amount
    return order


def _generate_order_number():
    year = timezone.now().year
    while True:
        number = f"HB-{year}-{secrets.randbelow(9000) + 1000}"
        if not Order.objects.filter(order_number=number).exists():
            return number


def _lock_cart(user):
    cart, _ = Cart.objects.get_or_create(user=user)
    return Cart.objects.select_for_update().get(pk=cart.pk)


# ---------------------------------------------------------------------------
# Cart helpers used by quotes and cart APIs
# ---------------------------------------------------------------------------


def add_pending_quote_item_to_cart(user, quote_item):
    cart = _lock_cart(user)
    item, created = CartItem.objects.get_or_create(
        cart=cart,
        quote_item=quote_item,
        defaults={
            "variant_id": quote_item.variant_id,
            "requested_quantity": quote_item.quantity,
            "effective_quantity": quote_item.quantity,
            "unit_price_snapshot": None,
        },
    )
    if not created:
        item.variant_id = quote_item.variant_id
        item.requested_quantity = quote_item.quantity
        item.effective_quantity = quote_item.quantity
        item.unit_price_snapshot = None
        item.save(
            update_fields=[
                "variant_id",
                "requested_quantity",
                "effective_quantity",
                "unit_price_snapshot",
                "updated_at",
            ]
        )
    cart.save(update_fields=["updated_at"])
    return item


def add_accepted_quote_item_to_cart(user, quote_item):
    cart = _lock_cart(user)
    item, created = CartItem.objects.get_or_create(
        cart=cart,
        quote_item=quote_item,
        defaults={
            "variant_id": quote_item.variant_id,
            "requested_quantity": quote_item.quantity,
            "effective_quantity": quote_item.quantity,
            "unit_price_snapshot": quote_item.quoted_unit_price,
        },
    )
    if not created:
        item.variant_id = quote_item.variant_id
        item.requested_quantity = quote_item.quantity
        item.effective_quantity = quote_item.quantity
        item.unit_price_snapshot = quote_item.quoted_unit_price
        item.save(
            update_fields=[
                "variant_id",
                "requested_quantity",
                "effective_quantity",
                "unit_price_snapshot",
                "updated_at",
            ]
        )
    cart.save(update_fields=["updated_at"])
    return item


def remove_quote_item_from_cart(user, quote_item):
    cart = Cart.objects.select_for_update().filter(user=user).first()
    if cart is None:
        return 0
    deleted, _ = CartItem.objects.filter(cart=cart, quote_item=quote_item).delete()
    cart.save(update_fields=["updated_at"])
    return deleted


def _unit_price_for_item(item, variants, quote_items):
    if item.quote_item_id is not None:
        quote_item = quote_items.get(item.quote_item_id)
        return quote_item.quoted_unit_price if quote_item is not None else None
    variant = variants.get(item.variant_id)
    return variant.fixed_price if variant is not None else None


def _compute_cart_blockers(items, variants, quote_items, now):
    blockers = []
    if not items:
        blockers.append("سبد خرید خالی است.")
        return blockers
    for item in items:
        variant = variants.get(item.variant_id)
        if variant is None or not variant.is_active or not variant.product.is_active:
            blockers.append("یکی از محصولات سبد خرید در حال حاضر فعال نیست.")
            continue
        label = f"{variant.product.name} - {variant.variant_name}"
        if item.quote_item_id is not None:
            quote_item = quote_items.get(item.quote_item_id)
            if quote_item is None:
                blockers.append("اطلاعات استعلام یکی از اقلام سبد خرید یافت نشد.")
                continue
            if quote_item.status == QuoteRequestItem.Status.EXPIRED or (
                quote_item.expires_at is not None and quote_item.expires_at <= now
            ):
                blockers.append(
                    f"مهلت قیمت استعلام «{label}» منقضی شده است؛ لطفاً آن را حذف "
                    "یا مجدداً استعلام کنید."
                )
                continue
            if quote_item.status != QuoteRequestItem.Status.ACCEPTED:
                blockers.append(
                    f"قیمت استعلام «{label}» هنوز پذیرفته نشده است؛ لطفاً آن را حذف "
                    "کنید یا منتظر پاسخ بمانید."
                )
                continue
            if quote_item.quoted_unit_price is None:
                blockers.append(f"قیمت استعلام «{label}» هنوز تعیین نشده است.")
                continue
            if quote_item.expires_at is None:
                blockers.append(f"مهلت قیمت استعلام «{label}» نامعتبر است.")
        else:
            if variant.fixed_price is None or variant.fixed_price <= 0:
                blockers.append(f"قیمت ثابت «{label}» نامعتبر است.")
    return blockers


def _compute_cart_subtotal(items, variants, quote_items):
    subtotal = 0
    for item in items:
        price = _unit_price_for_item(item, variants, quote_items)
        if price is not None and price > 0:
            subtotal += _line_total(item.effective_quantity, price)
    return subtotal


def get_cart_state(user):
    with transaction.atomic():
        cart, _ = Cart.objects.get_or_create(user=user)
        planned_quote_ids = sorted(
            set(
                CartItem.objects.filter(
                    cart=cart, quote_item__isnull=False
                ).values_list("quote_item_id", flat=True)
            ),
            key=str,
        )
        quote_items = {}
        if planned_quote_ids:
            from apps.quotes import services as quote_services

            quote_items = quote_services.lock_and_expire_quote_items(
                planned_quote_ids
            )
        cart = Cart.objects.select_for_update().get(pk=cart.pk)
        items = list(
            CartItem.objects.select_for_update()
            .filter(cart=cart)
            .order_by("created_at", "id")
        )
        variant_ids = sorted({item.variant_id for item in items}, key=str)
        variants = {
            variant.id: variant
            for variant in ProductVariant.objects.select_related("product").filter(
                pk__in=variant_ids
            )
        }
        missing_quote_ids = sorted(
            {
                item.quote_item_id
                for item in items
                if item.quote_item_id and item.quote_item_id not in quote_items
            },
            key=str,
        )
        if missing_quote_ids:
            quote_items.update(
                {
                    quote_item.id: quote_item
                    for quote_item in QuoteRequestItem.objects.filter(
                        pk__in=missing_quote_ids
                    )
                }
            )
        now = timezone.now()
        updated_items = []
        for item in items:
            if item.quote_item_id is None:
                variant = variants.get(item.variant_id)
                if (
                    variant is not None
                    and variant.fixed_price is not None
                    and item.unit_price_snapshot != variant.fixed_price
                ):
                    old_price = item.unit_price_snapshot
                    item.unit_price_snapshot = variant.fixed_price
                    item.save(
                        update_fields=["unit_price_snapshot", "updated_at"]
                    )
                    updated_items.append(
                        {
                            "item_id": str(item.id),
                            "sku": variant.sku,
                            "variant_name": variant.variant_name,
                            "old_price": old_price,
                            "new_price": variant.fixed_price,
                        }
                    )
        blockers = _compute_cart_blockers(items, variants, quote_items, now)
        subtotal = _compute_cart_subtotal(items, variants, quote_items)
        for item in items:
            item.variant = variants.get(item.variant_id)
            if item.quote_item_id is not None:
                item.quote_item = quote_items.get(item.quote_item_id)
        return {
            "cart": cart,
            "items": items,
            "updated_items": updated_items,
            "price_updated": bool(updated_items),
            "checkout_blockers": blockers,
            "can_checkout": bool(items) and not blockers,
            "items_subtotal": subtotal,
        }


def add_fixed_item(*, user, variant, quantity, request=None):
    with transaction.atomic():
        variant = (
            ProductVariant.objects.select_related("product")
            .filter(pk=variant.pk)
            .first()
        )
        if variant is None or not variant.is_active or not variant.product.is_active:
            message = "این محصول در حال حاضر فعال نیست."
            raise ValidationError(detail=message, details={"variant_id": [message]})
        if variant.pricing_type != ProductVariant.PricingType.FIXED:
            message = "برای محصولات استعلامی باید ابتدا درخواست استعلام قیمت ثبت کنید."
            raise ValidationError(detail=message, details={"variant_id": [message]})
        requested = catalog_services._coerce_positive_quantity(quantity)
        effective, was_rounded = catalog_services.calculate_effective_quantity(
            variant, requested
        )
        cart = _lock_cart(user)
        item = (
            CartItem.objects.select_for_update()
            .filter(cart=cart, variant=variant, quote_item__isnull=True)
            .first()
        )
        created = False
        if item is None:
            item = CartItem.objects.create(
                cart=cart,
                variant=variant,
                requested_quantity=requested,
                effective_quantity=effective,
                unit_price_snapshot=variant.fixed_price,
                quote_item=None,
            )
            created = True
        else:
            item.requested_quantity = requested
            item.effective_quantity = effective
            item.unit_price_snapshot = variant.fixed_price
            item.save(
                update_fields=[
                    "requested_quantity",
                    "effective_quantity",
                    "unit_price_snapshot",
                    "updated_at",
                ]
            )
        cart.save(update_fields=["updated_at"])
        item.variant = variant
        return item, was_rounded, created


def update_cart_item(*, user, item_id, quantity):
    with transaction.atomic():
        cart = Cart.objects.select_for_update().filter(user=user).first()
        if cart is None:
            raise NotFoundError(detail="آیتم سبد خرید مورد نظر یافت نشد.")
        item = (
            CartItem.objects.select_for_update()
            .filter(pk=item_id, cart=cart)
            .first()
        )
        if item is None:
            raise NotFoundError(detail="آیتم سبد خرید مورد نظر یافت نشد.")
        if item.quote_item_id is not None:
            message = "مقدار اقلام استعلامی پس از پذیرش قابل تغییر نیست."
            raise ValidationError(detail=message, details={"quantity": [message]})
        variant = (
            ProductVariant.objects.select_related("product")
            .filter(pk=item.variant_id)
            .first()
        )
        if variant is None or not variant.is_active or not variant.product.is_active:
            message = "این محصول در حال حاضر فعال نیست."
            raise ValidationError(detail=message, details={"variant_id": [message]})
        requested = catalog_services._coerce_positive_quantity(quantity)
        effective, was_rounded = catalog_services.calculate_effective_quantity(
            variant, requested
        )
        item.requested_quantity = requested
        item.effective_quantity = effective
        item.save(
            update_fields=[
                "requested_quantity",
                "effective_quantity",
                "updated_at",
            ]
        )
        cart.save(update_fields=["updated_at"])
        item.variant = variant
        return item, was_rounded


def delete_cart_item(*, user, item_id):
    with transaction.atomic():
        cart = Cart.objects.select_for_update().filter(user=user).first()
        if cart is None:
            raise NotFoundError(detail="آیتم سبد خرید مورد نظر یافت نشد.")
        item = (
            CartItem.objects.select_for_update()
            .filter(pk=item_id, cart=cart)
            .first()
        )
        if item is None:
            raise NotFoundError(detail="آیتم سبد خرید مورد نظر یافت نشد.")
        item.delete()
        cart.save(update_fields=["updated_at"])


# ---------------------------------------------------------------------------
# Checkout / order creation
# ---------------------------------------------------------------------------


def create_order(*, user, shipping_method, shipping_address=None, request=None):
    normalized_method = str(shipping_method).strip().upper()
    if normalized_method == "SELF_PICKUP":
        normalized_method = Order.ShippingMethod.CUSTOMER_PICKUP
    if normalized_method not in Order.ShippingMethod.values:
        message = "روش ارسال باید CUSTOMER_PICKUP یا COMPANY_DELIVERY باشد."
        raise ValidationError(
            detail=message, details={"shipping_method": [message]}
        )
    if shipping_address is None:
        shipping_address = {}
    if not isinstance(shipping_address, dict):
        message = "آدرس ارسال باید به صورت شیء باشد."
        raise ValidationError(
            detail=message, details={"shipping_address": [message]}
        )
    if normalized_method == Order.ShippingMethod.COMPANY_DELIVERY and not shipping_address:
        message = "برای ارسال با شرکت، آدرس ارسال الزامی است."
        raise ValidationError(
            detail=message, details={"shipping_address": [message]}
        )
    if normalized_method == Order.ShippingMethod.CUSTOMER_PICKUP:
        shipping_address = {}

    outcome = None
    with transaction.atomic():
        cart, _ = Cart.objects.get_or_create(user=user)
        planned_quote_ids = sorted(
            set(
                CartItem.objects.filter(
                    cart=cart, quote_item__isnull=False
                ).values_list("quote_item_id", flat=True)
            ),
            key=str,
        )
        quote_items = {}
        if planned_quote_ids:
            from apps.quotes import services as quote_services

            quote_items = quote_services.lock_and_expire_quote_items(
                planned_quote_ids
            )
        cart = Cart.objects.select_for_update().get(pk=cart.pk)
        items = list(
            CartItem.objects.select_for_update()
            .filter(cart=cart)
            .order_by("created_at", "id")
        )
        if not items:
            message = "سبد خرید خالی است."
            raise ValidationError(detail=message, details={"cart": [message]})

        missing_quote_ids = sorted(
            {
                item.quote_item_id
                for item in items
                if item.quote_item_id and item.quote_item_id not in quote_items
            },
            key=str,
        )
        if missing_quote_ids:
            from apps.quotes import services as quote_services

            quote_items.update(
                quote_services.lock_and_expire_quote_items(missing_quote_ids)
            )

        variant_ids = sorted({item.variant_id for item in items}, key=str)
        variants = {
            variant.id: variant
            for variant in ProductVariant.objects.select_for_update()
            .filter(pk__in=variant_ids)
            .order_by("id")
        }
        products = Product.objects.in_bulk(
            list({variant.product_id for variant in variants.values()})
        )
        now = timezone.now()
        blockers = _compute_cart_blockers(items, variants, quote_items, now)
        if blockers:
            raise CheckoutLocked(details={"blockers": blockers})

        updated_items = []
        for item in items:
            if item.quote_item_id is None:
                variant = variants.get(item.variant_id)
                if variant is None:
                    continue
                if item.unit_price_snapshot != variant.fixed_price:
                    old_price = item.unit_price_snapshot
                    item.unit_price_snapshot = variant.fixed_price
                    item.save(
                        update_fields=["unit_price_snapshot", "updated_at"]
                    )
                    updated_items.append(
                        {
                            "item_id": str(item.id),
                            "sku": variant.sku,
                            "variant_name": variant.variant_name,
                            "old_price": old_price,
                            "new_price": variant.fixed_price,
                        }
                    )

        if updated_items:
            cart.save(update_fields=["updated_at"])
            outcome = ("price_changed", updated_items)
        else:
            initial_status = (
                Order.Status.AWAITING_SHIPPING_QUOTE
                if normalized_method == Order.ShippingMethod.COMPANY_DELIVERY
                else Order.Status.AWAITING_CONTRACT_ACCEPTANCE
            )
            order = Order.objects.create(
                order_number=_generate_order_number(),
                user=user,
                status=initial_status,
                shipping_method=normalized_method,
                shipping_address=shipping_address,
                shipping_cost=0,
                items_subtotal=0,
                total_amount=0,
                deposit_amount=0,
                paid_amount=0,
                remaining_balance=0,
            )
            subtotal = 0
            for item in items:
                variant = variants[item.variant_id]
                product = products.get(variant.product_id)
                if item.quote_item_id is not None:
                    quote_item = quote_items[item.quote_item_id]
                    pricing_source = OrderItem.PricingSource.QUOTE
                    unit_price = quote_item.quoted_unit_price
                    quote_expires_at = quote_item.expires_at
                    source_quote_item_id = quote_item.id
                else:
                    pricing_source = OrderItem.PricingSource.FIXED
                    unit_price = variant.fixed_price
                    quote_expires_at = None
                    source_quote_item_id = None
                quantity = item.effective_quantity
                line_total = _line_total(quantity, unit_price)
                OrderItem.objects.create(
                    order=order,
                    variant=variant,
                    product_name_snapshot=product.name if product else "",
                    variant_name_snapshot=variant.variant_name,
                    sku_snapshot=variant.sku,
                    sales_unit_snapshot=variant.sales_unit,
                    pricing_source=pricing_source,
                    source_quote_item_id=source_quote_item_id,
                    quote_expires_at=quote_expires_at,
                    quantity=quantity,
                    unit_price=unit_price,
                    line_total=line_total,
                )
                subtotal += line_total
            order.items_subtotal = subtotal
            order.total_amount = subtotal + order.shipping_cost
            order.deposit_amount = _deposit_amount(order.total_amount)
            order.paid_amount = 0
            order.remaining_balance = order.total_amount
            order.save()
            CartItem.objects.filter(cart=cart).delete()
            cart.save(update_fields=["updated_at"])
            outcome = ("created", order)

    if outcome[0] == "price_changed":
        message = (
            "قیمت برخی اقلام سبد خرید تغییر کرده است. لطفاً تغییرات را تأیید کنید "
            "و مجدداً ثبت سفارش را انجام دهید."
        )
        raise PriceChanged(
            detail=message,
            details={
                "price_updated": True,
                "updated_items": outcome[1],
                "message": message,
            },
        )
    return outcome[1]


# ---------------------------------------------------------------------------
# Order snapshots, shipping, state transitions, revisions
# ---------------------------------------------------------------------------


def _order_item_snapshot(item):
    return {
        "id": str(item.id),
        "variant_id": str(item.variant_id),
        "product_name": item.product_name_snapshot,
        "variant_name": item.variant_name_snapshot,
        "sku": item.sku_snapshot,
        "sales_unit": item.sales_unit_snapshot,
        "pricing_source": item.pricing_source,
        "source_quote_item_id": (
            str(item.source_quote_item_id) if item.source_quote_item_id else None
        ),
        "quote_expires_at": (
            item.quote_expires_at.isoformat() if item.quote_expires_at else None
        ),
        "quantity": str(item.quantity),
        "unit_price": item.unit_price,
        "line_total": item.line_total,
    }


def _order_revision_snapshot(order, items=None):
    if items is None:
        items = list(order.items.all().order_by("created_at", "id"))
    return {
        "items": [_order_item_snapshot(item) for item in items],
        "items_subtotal": order.items_subtotal,
        "shipping_cost": order.shipping_cost,
        "total_amount": order.total_amount,
        "deposit_amount": order.deposit_amount,
        "paid_amount": order.paid_amount,
        "remaining_balance": order.remaining_balance,
    }


def _order_snapshot(order, items=None):
    snapshot = _order_revision_snapshot(order, items)
    snapshot.update(
        {
            "id": str(order.id),
            "order_number": order.order_number,
            "user_id": str(order.user_id),
            "status": order.status,
            "shipping_method": order.shipping_method,
            "shipping_address": order.shipping_address,
            "shipping_note": order.shipping_note,
        }
    )
    return snapshot


def order_quote_blockers(order, now=None):
    now = now or timezone.now()
    blockers = []
    for item in order.items.all():
        if item.pricing_source == OrderItem.PricingSource.QUOTE and (
            item.quote_expires_at is None or item.quote_expires_at <= now
        ):
            blockers.append(
                f"مهلت قیمت استعلام «{item.product_name_snapshot} - "
                f"{item.variant_name_snapshot}» منقضی شده است؛ لطفاً آن را حذف "
                "کنید یا سفارش را لغو و درخواست استعلام جدید ثبت کنید."
            )
    return blockers


def ensure_order_ready_for_deposit(order):
    blockers = order_quote_blockers(order)
    if (
        order.shipping_method == Order.ShippingMethod.COMPANY_DELIVERY
        and order.status == Order.Status.AWAITING_SHIPPING_QUOTE
    ):
        blockers.append("هزینه ارسال هنوز توسط مدیر اعلام نشده است.")
    if blockers:
        message = (
            "سفارش دارای آیتم استعلامی منقضی‌شده است؛ ابتدا آن را حذف کنید یا "
            "سفارش را لغو و درخواست استعلام جدید ثبت کنید."
        )
        raise CheckoutLocked(detail=message, details={"blockers": blockers})


def set_order_shipping(*, actor, order, shipping_cost, shipping_note=None, request=None):
    if isinstance(shipping_cost, bool):
        shipping_cost = None
    try:
        cost = int(shipping_cost)
    except (TypeError, ValueError) as exc:
        message = "هزینه ارسال باید عدد صحیح غیرمنفی به تومان باشد."
        raise ValidationError(
            detail=message, details={"shipping_cost": [message]}
        ) from exc
    if cost < 0:
        message = "هزینه ارسال نباید منفی باشد."
        raise ValidationError(
            detail=message, details={"shipping_cost": [message]}
        )
    note = shipping_note.strip() if isinstance(shipping_note, str) else None
    if isinstance(note, str) and not note:
        note = None

    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=order.pk)
        if order.status != Order.Status.AWAITING_SHIPPING_QUOTE:
            message = "تعیین هزینه ارسال فقط برای سفارش‌های در انتظار استعلام ارسال مجاز است."
            raise InvalidStateTransition(
                detail=message, details={"status": [message]}
            )
        before = _order_snapshot(order)
        order.shipping_cost = cost
        order.shipping_note = note
        _recalculate_totals(order, update_deposit=True)
        order.status = Order.Status.AWAITING_CONTRACT_ACCEPTANCE
        order.save()
        after = _order_snapshot(order)
        _audit(
            actor=actor,
            action="order.set_shipping",
            entity_id=order.id,
            before=before,
            after=after,
            request=request,
        )
        return order


def update_order_status(*, actor, order, status, request=None):
    target = str(status).strip().upper()
    if target not in (Order.Status.COMPLETED, Order.Status.CANCELLED):
        message = "وضعیت مقصد باید COMPLETED یا CANCELLED باشد."
        raise ValidationError(detail=message, details={"status": [message]})

    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=order.pk)
        if order.status in (Order.Status.COMPLETED, Order.Status.CANCELLED):
            message = "سفارش در وضعیت نهایی قرار دارد."
            raise InvalidStateTransition(
                detail=message, details={"status": [message]}
            )
        if target == Order.Status.COMPLETED:
            if order.status != Order.Status.DEPOSIT_PAID_IN_PROGRESS:
                message = "سفارش تنها پس از پرداخت بیعانه و در وضعیت در حال انجام قابل تکمیل است."
                raise InvalidStateTransition(
                    detail=message, details={"status": [message]}
                )
            if order.remaining_balance > 0:
                message = "تا زمانی که مانده حساب تسویه نشده، سفارش قابل تکمیل نیست."
                raise InvalidStateTransition(
                    detail=message, details={"remaining_balance": [message]}
                )
        before = _order_snapshot(order)
        order.status = target
        order.save(update_fields=["status", "updated_at"])
        after = _order_snapshot(order)
        _audit(
            actor=actor,
            action="order.update_status",
            entity_id=order.id,
            before=before,
            after=after,
            request=request,
        )
        return order


def remove_expired_order_item(*, user, order_number, item_id):
    with transaction.atomic():
        order = (
            Order.objects.select_for_update()
            .filter(order_number=order_number, user=user)
            .first()
        )
        if order is None:
            raise NotFoundError(detail="سفارش مورد نظر یافت نشد.")
        item = (
            OrderItem.objects.select_for_update()
            .filter(pk=item_id, order=order)
            .first()
        )
        if item is None:
            raise NotFoundError(detail="آیتم سفارش مورد نظر یافت نشد.")
        if order.status in (
            Order.Status.DEPOSIT_PAID_IN_PROGRESS,
            Order.Status.COMPLETED,
            Order.Status.CANCELLED,
        ):
            message = "حذف آیتم پس از پرداخت بیعانه مجاز نیست."
            raise InvalidStateTransition(
                detail=message, details={"status": [message]}
            )
        from apps.billing.models import ContractSnapshot

        if ContractSnapshot.objects.filter(order_id=order.id).exists():
            message = (
                "پس از پذیرش قرارداد امکان حذف آیتم وجود ندارد؛ لطفاً سفارش را لغو کنید."
            )
            raise InvalidStateTransition(
                detail=message, details={"status": [message]}
            )
        now = timezone.now()
        if (
            item.pricing_source != OrderItem.PricingSource.QUOTE
            or item.quote_expires_at is None
            or item.quote_expires_at > now
        ):
            message = "این آیتم منقضی نشده است و با این عملیات قابل حذف نیست."
            raise ValidationError(detail=message, details={"item_id": [message]})
        item.delete()
        _recalculate_totals(order, update_deposit=True)
        order.save()
        return order


def revise_order_items(
    *,
    actor,
    order,
    reason,
    item_updates=None,
    add_items=None,
    remove_item_ids=None,
    request=None,
):
    reason_text = reason.strip() if isinstance(reason, str) else ""
    if not reason_text:
        message = "ثبت دلیل ویرایش الزامی است."
        raise ValidationError(detail=message, details={"reason": [message]})
    item_updates = item_updates or []
    add_items = add_items or []
    remove_item_ids = remove_item_ids or []

    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=order.pk)
        if order.status != Order.Status.DEPOSIT_PAID_IN_PROGRESS:
            message = "ویرایش اقلام فقط پس از پرداخت بیعانه و در وضعیت در حال انجام مجاز است."
            raise InvalidStateTransition(
                detail=message, details={"status": [message]}
            )
        items = list(
            OrderItem.objects.select_for_update()
            .filter(order=order)
            .order_by("id")
        )
        items_by_id = {item.id: item for item in items}
        before = _order_revision_snapshot(order, items)

        update_map = {}
        for entry in item_updates:
            item_id = entry["item_id"]
            if item_id not in items_by_id:
                message = "آیتم مورد نظر در این سفارش یافت نشد."
                raise ValidationError(detail=message, details={"items": [message]})
            update_map[item_id] = entry["quantity"]
        for item_id in remove_item_ids:
            if item_id not in items_by_id:
                message = "آیتم مورد نظر در این سفارش یافت نشد."
                raise ValidationError(detail=message, details={"items": [message]})

        variant_ids = {
            items_by_id[item_id].variant_id for item_id in update_map
        } | {entry["variant"].id for entry in add_items}
        variants = {
            variant.id: variant
            for variant in ProductVariant.objects.select_for_update()
            .filter(pk__in=sorted(variant_ids, key=str))
            .order_by("id")
        }

        for item_id, quantity in update_map.items():
            item = items_by_id[item_id]
            variant = variants.get(item.variant_id)
            if variant is None:
                message = "واریانت مربوط به آیتم سفارش یافت نشد."
                raise ValidationError(detail=message, details={"items": [message]})
            effective, _ = catalog_services.calculate_effective_quantity(
                variant, quantity
            )
            item.quantity = effective
            item.line_total = _line_total(effective, item.unit_price)
            item.save(update_fields=["quantity", "line_total", "updated_at"])

        for item_id in remove_item_ids:
            items_by_id[item_id].delete()
            items_by_id.pop(item_id)

        for entry in add_items:
            variant = ProductVariant.objects.select_related("product").filter(
                pk=entry["variant"].pk
            ).first()
            if variant is None or not variant.is_active or not variant.product.is_active:
                message = "واریانت انتخابی فعال نیست."
                raise ValidationError(
                    detail=message, details={"add_items": [message]}
                )
            if variant.pricing_type != ProductVariant.PricingType.FIXED:
                message = "افزودن واریانت استعلامی در ویرایش سفارش مجاز نیست."
                raise ValidationError(
                    detail=message, details={"add_items": [message]}
                )
            effective, _ = catalog_services.calculate_effective_quantity(
                variant, entry["quantity"]
            )
            OrderItem.objects.create(
                order=order,
                variant=variant,
                product_name_snapshot=variant.product.name,
                variant_name_snapshot=variant.variant_name,
                sku_snapshot=variant.sku,
                sales_unit_snapshot=variant.sales_unit,
                pricing_source=OrderItem.PricingSource.FIXED,
                source_quote_item=None,
                quote_expires_at=None,
                quantity=effective,
                unit_price=variant.fixed_price,
                line_total=_line_total(effective, variant.fixed_price),
            )

        if not OrderItem.objects.filter(order=order).exists():
            message = "سفارش باید حداقل یک آیتم داشته باشد."
            raise ValidationError(detail=message, details={"items": [message]})

        _recalculate_totals(order, update_deposit=False)
        order.save()
        after_items = list(
            OrderItem.objects.filter(order=order).order_by("created_at", "id")
        )
        after = _order_revision_snapshot(order, after_items)
        OrderRevisionLog.objects.create(
            order=order,
            edited_by=actor,
            reason=reason_text,
            previous_snapshot=before,
            new_snapshot=after,
        )
        _audit(
            actor=actor,
            action="order.revise_items",
            entity_id=order.id,
            before=before,
            after=after,
            request=request,
        )
        return order
