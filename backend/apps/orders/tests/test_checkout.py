from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import AuditLog
from apps.catalog.models import ProductVariant
from apps.core.exceptions import CheckoutLocked
from apps.orders import services as order_services
from apps.orders.models import CartItem, Order, OrderItem
from apps.quotes import services as quote_services
from apps.quotes.models import QuoteRequestItem

from .helpers import (
    add_cart_item,
    make_quoted_item,
    make_variant,
    post_order,
)

pytestmark = pytest.mark.django_db


def _submit_quote(client, key, variant, quantity="2"):
    return client.post(
        "/api/v1/quotes/",
        {
            "items": [
                {"variant_id": str(variant.id), "quantity": str(quantity)}
            ]
        },
        format="json",
        HTTP_IDEMPOTENCY_KEY=key,
    )


def _accept_quote(client, quote_id, item_id):
    return client.post(
        f"/api/v1/quotes/{quote_id}/items/{item_id}/decide/",
        {"decision": "ACCEPT"},
        format="json",
    )


def test_pending_quote_item_locks_checkout_until_explicitly_removed(
    customer_client, category
):
    fixed = make_variant(category, sku="CHK-FIXED", fixed_price=100000)
    quote_variant = make_variant(category, sku="CHK-QUOTE", pricing_type="QUOTE")
    assert add_cart_item(customer_client, fixed, 2).status_code == 201
    submitted = _submit_quote(customer_client, "chk-mix-1", quote_variant, "3")
    assert submitted.status_code == 201
    pending_item_id = submitted.json()["items"][0]["id"]

    cart = customer_client.get("/api/v1/cart/").json()
    assert len(cart["items"]) == 2
    assert cart["can_checkout"] is False
    assert len(cart["checkout_blockers"]) == 1
    assert "پذیرفته نشده" in cart["checkout_blockers"][0]
    quote_line = next(item for item in cart["items"] if item["is_quote"])
    assert quote_line["quote_status"] == "PENDING"
    assert quote_line["unit_price_snapshot"] is None
    assert quote_line["line_total"] is None
    assert cart["items_subtotal"] == 200000

    locked = post_order(customer_client, key="chk-mix-order-1")
    assert locked.status_code == 409
    body = locked.json()
    assert body["error"]["code"] == "CHECKOUT_LOCKED"
    assert body["error"]["details"]["blockers"]
    assert Order.objects.count() == 0
    assert CartItem.objects.filter(quote_item_id=pending_item_id).exists()

    cart_item = CartItem.objects.get(quote_item_id=pending_item_id)
    removed = customer_client.delete(f"/api/v1/cart/items/{cart_item.id}/")
    assert removed.status_code == 204

    cart_after = customer_client.get("/api/v1/cart/").json()
    assert cart_after["can_checkout"] is True
    assert cart_after["items_subtotal"] == 200000

    created = post_order(customer_client, key="chk-mix-order-1")
    assert created.status_code == 201
    order = created.json()
    assert order["status"] == "AWAITING_CONTRACT_ACCEPTANCE"
    assert order["shipping_method"] == "CUSTOMER_PICKUP"
    assert order["shipping_address"] == {}
    assert order["shipping_cost"] == 0
    assert order["items_subtotal"] == 200000
    assert order["total_amount"] == 200000
    assert order["deposit_amount"] == 10000
    assert order["paid_amount"] == 0
    assert order["remaining_balance"] == 200000
    assert len(order["items"]) == 1
    assert order["items"][0]["pricing_source"] == "FIXED"
    assert Order.objects.count() == 1
    assert CartItem.objects.count() == 0

    empty_cart = customer_client.get("/api/v1/cart/").json()
    assert empty_cart["items"] == []
    assert empty_cart["can_checkout"] is False


def test_unanswered_quote_still_blocks_even_after_admin_price_response(
    customer_client, admin_client, category
):
    quote_variant = make_variant(category, sku="CHK-UNACC", pricing_type="QUOTE")
    submitted = _submit_quote(customer_client, "chk-unacc", quote_variant, "1")
    quote_id = submitted.json()["id"]
    item_id = submitted.json()["items"][0]["id"]
    admin_client.patch(
        f"/api/v1/admin/quotes/{quote_id}/items/{item_id}/",
        {"quoted_unit_price": 450000, "validity_hours": 24},
        format="json",
    )
    cart = customer_client.get("/api/v1/cart/").json()
    assert cart["can_checkout"] is False
    assert any("پذیرفته نشده" in blocker for blocker in cart["checkout_blockers"])
    locked = post_order(customer_client, key="chk-unacc-order")
    assert locked.status_code == 409
    assert locked.json()["error"]["code"] == "CHECKOUT_LOCKED"


def test_mixed_cart_with_accepted_quote_and_fixed_item_creates_order(
    customer, customer_client, admin_client, sales_manager, category
):
    fixed = make_variant(category, sku="CHK-MIX-FIX", fixed_price=100000)
    quote_variant = make_variant(category, sku="CHK-MIX-Q", pricing_type="QUOTE")
    assert add_cart_item(customer_client, fixed, 2).status_code == 201
    quote, quote_item = make_quoted_item(
        sales_manager, customer, quote_variant,
        quantity="2", price=450000, validity_hours=24,
    )
    accepted = _accept_quote(customer_client, quote.id, quote_item.id)
    assert accepted.status_code == 200
    assert accepted.json()["status"] == "ACCEPTED"
    assert accepted.json()["quote_request_status"] == "CLOSED"

    cart = customer_client.get("/api/v1/cart/").json()
    assert cart["can_checkout"] is True
    assert cart["items_subtotal"] == 1100000
    quote_line = next(item for item in cart["items"] if item["is_quote"])
    assert quote_line["unit_price_snapshot"] == 450000
    assert quote_line["line_total"] == 900000
    assert quote_line["quote_status"] == "ACCEPTED"
    assert quote_line["quote_expires_at"] is not None

    created = post_order(
        customer_client,
        key="chk-mix-accepted",
        shipping_method="SELF_PICKUP",
    )
    assert created.status_code == 201
    order = created.json()
    assert order["status"] == "AWAITING_CONTRACT_ACCEPTANCE"
    assert order["shipping_method"] == "CUSTOMER_PICKUP"
    assert order["items_subtotal"] == 1100000
    assert order["deposit_amount"] == 55000
    assert order["remaining_balance"] == 1100000
    assert len(order["items"]) == 2
    quote_line_order = next(
        item for item in order["items"] if item["pricing_source"] == "QUOTE"
    )
    assert quote_line_order["unit_price"] == 450000
    assert quote_line_order["quantity"] == "2.000"
    assert quote_line_order["line_total"] == 900000
    assert quote_line_order["source_quote_item_id"] == str(quote_item.id)
    assert quote_line_order["quote_expires_at"] is not None
    fixed_line_order = next(
        item for item in order["items"] if item["pricing_source"] == "FIXED"
    )
    assert fixed_line_order["unit_price"] == 100000
    assert fixed_line_order["source_quote_item_id"] is None
    assert fixed_line_order["quote_expires_at"] is None


def test_order_creation_requires_idempotency_key_and_replays(customer_client, category):
    fixed = make_variant(category, sku="CHK-IDEM", fixed_price=100000)
    assert add_cart_item(customer_client, fixed, 2).status_code == 201

    missing = customer_client.post(
        "/api/v1/orders/", {"shipping_method": "CUSTOMER_PICKUP"}, format="json"
    )
    assert missing.status_code == 400
    assert missing.json()["error"]["code"] == "IDEMPOTENCY_KEY_REQUIRED"
    assert Order.objects.count() == 0

    first = post_order(customer_client, key="order-idem-1")
    assert first.status_code == 201
    order_number = first.json()["order_number"]
    assert order_number.startswith(f"HB-{timezone.now().year}-")

    replay = post_order(customer_client, key="order-idem-1")
    assert replay.status_code == 201
    assert replay.headers.get("Idempotent-Replayed") == "true"
    assert replay.json()["order_number"] == order_number
    assert Order.objects.count() == 1

    conflict = post_order(
        customer_client,
        key="order-idem-1",
        shipping_method="COMPANY_DELIVERY",
        shipping_address={"city": "تهران"},
    )
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"
    assert Order.objects.count() == 1


def test_order_creation_returns_in_progress_when_idempotency_lock_held(
    customer, customer_client, category
):
    import hashlib

    fixed = make_variant(category, sku="CHK-LOCK", fixed_price=1000)
    assert add_cart_item(customer_client, fixed, 1).status_code == 201
    user = customer
    key = "order-lock-held"
    digest = hashlib.sha256(f"user:{user.pk}:{key}".encode()).hexdigest()
    cache.add(f"idempotency:record:{digest}:lock", "1", timeout=30)
    response = post_order(customer_client, key=key)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "IDEMPOTENCY_IN_PROGRESS"
    assert Order.objects.count() == 0


def test_fixed_price_drift_is_detected_on_cart_and_requires_reconfirmation(
    customer_client, category
):
    fixed = make_variant(category, sku="CHK-DRIFT", fixed_price=100000)
    added = add_cart_item(customer_client, fixed, 2).json()
    assert added["item"]["unit_price_snapshot"] == 100000

    ProductVariant.objects.filter(pk=fixed.pk).update(fixed_price=120000)
    cart = customer_client.get("/api/v1/cart/").json()
    assert cart["price_updated"] is True
    assert len(cart["updated_items"]) == 1
    updated = cart["updated_items"][0]
    assert updated["sku"] == "CHK-DRIFT"
    assert updated["old_price"] == 100000
    assert updated["new_price"] == 120000
    assert cart["items"][0]["unit_price_snapshot"] == 120000
    assert cart["items_subtotal"] == 240000
    assert cart["can_checkout"] is True

    assert customer_client.get("/api/v1/cart/").json()["price_updated"] is False

    ProductVariant.objects.filter(pk=fixed.pk).update(fixed_price=130000)
    first_attempt = post_order(customer_client, key="order-drift-1")
    assert first_attempt.status_code == 409
    body = first_attempt.json()
    assert body["error"]["code"] == "PRICE_CHANGED"
    details = body["error"]["details"]
    assert details["price_updated"] is True
    assert details["updated_items"][0]["old_price"] == 120000
    assert details["updated_items"][0]["new_price"] == 130000
    assert "قیمت" in details["message"]
    assert Order.objects.count() == 0
    cart_item = CartItem.objects.get()
    assert cart_item.unit_price_snapshot == 130000
    assert CartItem.objects.count() == 1

    retry = post_order(customer_client, key="order-drift-1")
    assert retry.status_code == 201
    order = retry.json()
    assert Order.objects.count() == 1
    assert order["items"][0]["unit_price"] == 130000
    assert order["items_subtotal"] == 260000
    assert order["total_amount"] == 260000
    assert order["deposit_amount"] == 13000
    assert order["remaining_balance"] == 260000
    assert CartItem.objects.count() == 0


def test_company_delivery_pauses_until_admin_sets_shipping_then_resumes(
    customer_client, admin_client, order_operator, content_manager, category
):
    fixed = make_variant(category, sku="CHK-DELIV", fixed_price=100000)
    assert add_cart_item(customer_client, fixed, 2).status_code == 201

    missing_address = post_order(
        customer_client, key="deliv-1", shipping_method="COMPANY_DELIVERY"
    )
    assert missing_address.status_code == 400
    assert missing_address.json()["error"]["code"] == "VALIDATION_ERROR"
    assert Order.objects.count() == 0

    created = post_order(
        customer_client,
        key="deliv-1",
        shipping_method="COMPANY_DELIVERY",
        shipping_address={"city": "تهران", "address": "خیابان آزادی"},
    )
    assert created.status_code == 201
    order = created.json()
    order_number = order["order_number"]
    assert order["status"] == "AWAITING_SHIPPING_QUOTE"
    assert order["shipping_cost"] == 0
    assert order["total_amount"] == 200000
    assert order["deposit_amount"] == 10000
    assert order["remaining_balance"] == 200000
    assert order["shipping_address"] == {"city": "تهران", "address": "خیابان آزادی"}

    set_shipping_url = f"/api/v1/admin/orders/{order_number}/set-shipping/"
    anonymous = APIClient().post(set_shipping_url, {"shipping_cost": 1}, format="json")
    assert anonymous.status_code == 401
    customer_attempt = customer_client.post(
        set_shipping_url, {"shipping_cost": 1}, format="json"
    )
    assert customer_attempt.status_code == 403
    from apps.catalog.tests.helpers import client_for

    forbidden = client_for(content_manager).post(
        set_shipping_url, {"shipping_cost": 1}, format="json"
    )
    assert forbidden.status_code == 403
    assert forbidden.json()["error"]["code"] == "PERMISSION_DENIED"

    negative = admin_client.post(set_shipping_url, {"shipping_cost": -1}, format="json")
    assert negative.status_code == 400
    assert negative.json()["error"]["code"] == "VALIDATION_ERROR"

    operator_client = client_for(order_operator)
    confirmed_delivery = operator_client.post(
        set_shipping_url,
        {"shipping_cost": 250000, "shipping_note": "ارسال با نیسان"},
        format="json",
    )
    assert confirmed_delivery.status_code == 200
    updated = confirmed_delivery.json()
    assert updated["status"] == "AWAITING_CONTRACT_ACCEPTANCE"
    assert updated["shipping_cost"] == 250000
    assert updated["shipping_note"] == "ارسال با نیسان"
    assert updated["items_subtotal"] == 200000
    assert updated["total_amount"] == 450000
    assert updated["deposit_amount"] == 22500
    assert updated["remaining_balance"] == 450000

    log = AuditLog.objects.get(action="order.set_shipping")
    assert log.actor == order_operator
    assert log.entity_type == "Order"
    assert str(log.entity_id) == updated["id"]
    assert log.changes["before"]["status"] == "AWAITING_SHIPPING_QUOTE"
    assert log.changes["after"]["status"] == "AWAITING_CONTRACT_ACCEPTANCE"
    assert log.changes["after"]["shipping_cost"] == 250000
    assert log.changes["after"]["total_amount"] == 450000
    assert log.changes["after"]["deposit_amount"] == 22500

    second = admin_client.post(
        set_shipping_url, {"shipping_cost": 300000}, format="json"
    )
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "INVALID_STATE_TRANSITION"

    missing_order = admin_client.post(
        "/api/v1/admin/orders/HB-0000-0000/set-shipping/",
        {"shipping_cost": 0},
        format="json",
    )
    assert missing_order.status_code == 404

    customer_view = customer_client.get(f"/api/v1/orders/{order_number}/")
    assert customer_view.status_code == 200
    assert customer_view.json()["status"] == "AWAITING_CONTRACT_ACCEPTANCE"
    assert customer_view.json()["total_amount"] == 450000


def test_expired_accepted_quote_locks_cart_checkout(
    customer, customer_client, sales_manager, category
):
    variant = make_variant(category, sku="CHK-EXP-CART", pricing_type="QUOTE")
    quote, item = make_quoted_item(
        sales_manager, customer, variant,
        quantity="2", price=450000, validity_hours=24,
    )
    assert _accept_quote(customer_client, quote.id, item.id).status_code == 200
    assert customer_client.get("/api/v1/cart/").json()["can_checkout"] is True

    QuoteRequestItem.objects.filter(pk=item.id).update(
        expires_at=timezone.now() - timedelta(minutes=1)
    )
    cart = customer_client.get("/api/v1/cart/").json()
    assert cart["can_checkout"] is False
    assert cart["items"][0]["quote_status"] == "EXPIRED"
    assert any("منقضی" in blocker for blocker in cart["checkout_blockers"])

    locked = post_order(customer_client, key="chk-exp-cart-order")
    assert locked.status_code == 409
    assert locked.json()["error"]["code"] == "CHECKOUT_LOCKED"
    assert Order.objects.count() == 0
    assert QuoteRequestItem.objects.get(pk=item.id).status == "EXPIRED"


def test_quote_expiration_mid_order_locks_deposit_and_allows_removal(
    customer, customer_client, admin_client, sales_manager, category
):
    fixed = make_variant(category, sku="MID-FIX", fixed_price=100000)
    quote_variant = make_variant(category, sku="MID-QUOTE", pricing_type="QUOTE")
    assert add_cart_item(customer_client, fixed, 1).status_code == 201
    quote, quote_item = make_quoted_item(
        sales_manager, customer, quote_variant,
        quantity="2", price=450000, validity_hours=24,
    )
    assert _accept_quote(customer_client, quote.id, quote_item.id).status_code == 200
    created = post_order(customer_client, key="mid-order-1")
    assert created.status_code == 201
    order_number = created.json()["order_number"]
    order = Order.objects.get(order_number=order_number)
    preview = customer_client.get(f"/api/v1/orders/{order_number}/").json()
    assert preview["quote_locked_for_deposit"] is False
    assert preview["quote_expiration_warnings"] == []

    quote_order_item = OrderItem.objects.get(
        order=order, pricing_source=OrderItem.PricingSource.QUOTE
    )
    OrderItem.objects.filter(pk=quote_order_item.id).update(
        quote_expires_at=timezone.now() - timedelta(minutes=1)
    )
    locked_view = customer_client.get(f"/api/v1/orders/{order_number}/").json()
    assert locked_view["quote_locked_for_deposit"] is True
    assert len(locked_view["quote_expiration_warnings"]) == 1
    assert "منقضی" in locked_view["quote_expiration_warnings"][0]

    with pytest.raises(CheckoutLocked):
        order_services.ensure_order_ready_for_deposit(order)

    non_expired_or_wrong_item = customer_client.post(
        f"/api/v1/orders/{order_number}/items/"
        f"{fixed_order_item_id(order, fixed)}/remove-expired/",
        format="json",
    )
    assert non_expired_or_wrong_item.status_code == 400
    assert non_expired_or_wrong_item.json()["error"]["code"] == "VALIDATION_ERROR"

    wrong_owner = customer_client.post(
        "/api/v1/orders/HB-0000-9999/items/"
        f"{quote_order_item.id}/remove-expired/",
        format="json",
    )
    assert wrong_owner.status_code == 404

    removed = customer_client.post(
        f"/api/v1/orders/{order_number}/items/{quote_order_item.id}/remove-expired/",
        format="json",
    )
    assert removed.status_code == 200
    body = removed.json()
    assert body["quote_locked_for_deposit"] is False
    assert body["quote_expiration_warnings"] == []
    assert len(body["items"]) == 1
    assert body["items"][0]["pricing_source"] == "FIXED"
    assert body["items_subtotal"] == 100000
    assert body["total_amount"] == 100000
    assert body["deposit_amount"] == 5000
    assert body["remaining_balance"] == 100000

    order.refresh_from_db()
    order_services.ensure_order_ready_for_deposit(order)


def fixed_order_item_id(order, variant):
    return OrderItem.objects.get(order=order, variant=variant).id


def test_expired_order_item_cannot_be_removed_after_deposit_paid(
    customer, customer_client, sales_manager, category
):
    quote_variant = make_variant(category, sku="POST-DEP-EXP", pricing_type="QUOTE")
    quote, quote_item = make_quoted_item(
        sales_manager, customer, quote_variant,
        quantity="1", price=200000, validity_hours=24,
    )
    assert _accept_quote(customer_client, quote.id, quote_item.id).status_code == 200
    order_number = post_order(customer_client, key="post-dep-exp").json()[
        "order_number"
    ]
    order = Order.objects.get(order_number=order_number)
    order_item = OrderItem.objects.get(order=order)
    OrderItem.objects.filter(pk=order_item.id).update(
        quote_expires_at=timezone.now() - timedelta(minutes=1)
    )
    Order.objects.filter(pk=order.pk).update(status=Order.Status.DEPOSIT_PAID_IN_PROGRESS)

    response = customer_client.post(
        f"/api/v1/orders/{order_number}/items/{order_item.id}/remove-expired/",
        format="json",
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "INVALID_STATE_TRANSITION"


def test_order_list_and_detail_are_owner_scoped(customer_client, other_client, category):
    fixed = make_variant(category, sku="CHK-SCOPE", fixed_price=100000)
    assert add_cart_item(customer_client, fixed, 1).status_code == 201
    created = post_order(customer_client, key="chk-scope-1").json()
    order_number = created["order_number"]

    listed = customer_client.get("/api/v1/orders/")
    assert listed.status_code == 200
    assert [order["order_number"] for order in listed.json()] == [order_number]
    detail = customer_client.get(f"/api/v1/orders/{order_number}/")
    assert detail.status_code == 200
    assert detail.json()["order_number"] == order_number
    assert detail.json()["revisions"] == []

    assert other_client.get("/api/v1/orders/").json() == []
    assert other_client.get(f"/api/v1/orders/{order_number}/").status_code == 404
    assert APIClient().get("/api/v1/orders/").status_code == 401
    assert APIClient().get(f"/api/v1/orders/{order_number}/").status_code == 401


def test_order_empty_cart_and_validation_errors(customer_client, category):
    empty = post_order(customer_client, key="empty-cart-order")
    assert empty.status_code == 400
    assert empty.json()["error"]["code"] == "VALIDATION_ERROR"

    fixed = make_variant(category, sku="CHK-VALID", fixed_price=1000)
    assert add_cart_item(customer_client, fixed, 1).status_code == 201
    invalid_method = post_order(
        customer_client, key="invalid-method", shipping_method="DRONE"
    )
    assert invalid_method.status_code == 400
    assert invalid_method.json()["error"]["code"] == "VALIDATION_ERROR"
    bad_address = post_order(
        customer_client,
        key="bad-address",
        shipping_method="COMPANY_DELIVERY",
        shipping_address=["not", "a", "dict"],
    )
    assert bad_address.status_code == 400
    assert Order.objects.count() == 0
