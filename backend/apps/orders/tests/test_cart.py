from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.orders.models import CartItem

from .helpers import add_cart_item, make_variant

pytestmark = pytest.mark.django_db

CART_URL = "/api/v1/cart/"


def test_cart_and_mutations_require_authentication(customer_client, category):
    fixed = make_variant(category, sku="CART-AUTH", fixed_price=100000)
    anonymous = APIClient()
    assert anonymous.get(CART_URL).status_code == 401
    assert add_cart_item(anonymous, fixed, 1).status_code == 401
    item_id = "00000000-0000-0000-0000-000000000000"
    assert anonymous.patch(
        f"/api/v1/cart/items/{item_id}/", {"quantity": "1"}, format="json"
    ).status_code == 401
    assert anonymous.delete(f"/api/v1/cart/items/{item_id}/").status_code == 401

    state = customer_client.get(CART_URL)
    assert state.status_code == 200
    body = state.json()
    assert body["items"] == []
    assert body["can_checkout"] is False
    assert body["checkout_blockers"] == ["سبد خرید خالی است."]
    assert body["items_subtotal"] == 0
    assert body["price_updated"] is False
    assert body["updated_items"] == []


def test_add_fixed_item_applies_package_rounding_and_moq(customer_client, category):
    variant = make_variant(
        category,
        sku="CART-ROUND",
        fixed_price=100000,
        allow_decimal=True,
        package_step="1.200",
        moq="10.000",
    )
    first = add_cart_item(customer_client, variant, "14.3")
    assert first.status_code == 201
    body = first.json()
    assert body["was_rounded"] is True
    assert Decimal(body["effective_quantity"]) == Decimal("14.400")
    item = body["item"]
    assert Decimal(item["requested_quantity"]) == Decimal("14.300")
    assert item["unit_price_snapshot"] == 100000
    assert item["is_quote"] is False
    assert item["line_total"] == 1440000
    item_id = item["id"]

    state = customer_client.get(CART_URL).json()
    assert state["can_checkout"] is True
    assert state["checkout_blockers"] == []
    assert state["items_subtotal"] == 1440000
    assert len(state["items"]) == 1

    below_moq = add_cart_item(customer_client, variant, "8")
    assert below_moq.status_code == 200
    below_body = below_moq.json()
    assert below_body["was_rounded"] is True
    assert Decimal(below_body["effective_quantity"]) == Decimal("10.800")
    assert CartItem.objects.count() == 1
    assert below_body["item"]["id"] == item_id

    patched = customer_client.patch(
        f"/api/v1/cart/items/{item_id}/", {"quantity": "2.5"}, format="json"
    )
    assert patched.status_code == 200
    assert patched.json()["was_rounded"] is True
    assert Decimal(patched.json()["effective_quantity"]) == Decimal("10.800")


def test_fixed_item_quantity_validation(customer_client, category):
    integer_only = make_variant(category, sku="CART-INT", fixed_price=1000)
    fixed = make_variant(category, sku="CART-VALID", fixed_price=1000)

    fractional = add_cart_item(customer_client, integer_only, "1.5")
    assert fractional.status_code == 400
    assert fractional.json()["error"]["code"] == "VALIDATION_ERROR"

    for bad_quantity in ("0", "-2"):
        resp = add_cart_item(customer_client, fixed, bad_quantity)
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "VALIDATION_ERROR"

    zero_decimal = add_cart_item(customer_client, fixed, "1.2300")
    assert zero_decimal.status_code == 400
    assert CartItem.objects.count() == 0


def test_cart_rejects_quote_and_inactive_variants(customer_client, category):
    quote_variant = make_variant(category, sku="CART-QUOTE", pricing_type="QUOTE")
    inactive_variant = make_variant(
        category, sku="CART-INACTIVE", fixed_price=1000, is_active=False
    )
    inactive_product = make_variant(
        category, sku="CART-INACTIVE-P", fixed_price=1000, product_active=False
    )
    for variant in (quote_variant, inactive_variant, inactive_product):
        response = add_cart_item(customer_client, variant, 1)
        assert response.status_code == 400
        assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert CartItem.objects.count() == 0

    missing = customer_client.post(
        "/api/v1/cart/items/",
        {
            "variant_id": "00000000-0000-0000-0000-000000000000",
            "quantity": "1",
        },
        format="json",
    )
    assert missing.status_code == 400
    assert missing.json()["error"]["code"] == "VALIDATION_ERROR"


def test_cart_item_update_delete_and_ownership(customer_client, other_client, category):
    variant = make_variant(category, sku="CART-OWN", fixed_price=50000)
    added = add_cart_item(customer_client, variant, 2).json()
    item_id = added["item"]["id"]

    other_patch = other_client.patch(
        f"/api/v1/cart/items/{item_id}/", {"quantity": "5"}, format="json"
    )
    assert other_patch.status_code == 404
    other_delete = other_client.delete(f"/api/v1/cart/items/{item_id}/")
    assert other_delete.status_code == 404

    updated = customer_client.patch(
        f"/api/v1/cart/items/{item_id}/", {"quantity": "4"}, format="json"
    )
    assert updated.status_code == 200
    assert updated.json()["item"]["line_total"] == 200000

    deleted = customer_client.delete(f"/api/v1/cart/items/{item_id}/")
    assert deleted.status_code == 204
    assert CartItem.objects.count() == 0
    assert customer_client.delete(f"/api/v1/cart/items/{item_id}/").status_code == 404
    assert (
        customer_client.patch(
            f"/api/v1/cart/items/{item_id}/", {"quantity": "1"}, format="json"
        ).status_code
        == 404
    )


def test_quote_cart_item_quantity_cannot_be_changed(
    customer, customer_client, sales_manager, category
):
    from .helpers import make_quoted_item

    variant = make_variant(category, sku="CART-QUOTE-LOCK", pricing_type="QUOTE")
    quote, item = make_quoted_item(sales_manager, customer, variant)
    accepted = customer_client.post(
        f"/api/v1/quotes/{quote.id}/items/{item.id}/decide/",
        {"decision": "ACCEPT"},
        format="json",
    )
    assert accepted.status_code == 200
    cart_item = CartItem.objects.get(quote_item=item)
    patch = customer_client.patch(
        f"/api/v1/cart/items/{cart_item.id}/", {"quantity": "9"}, format="json"
    )
    assert patch.status_code == 400
    assert patch.json()["error"]["code"] == "VALIDATION_ERROR"
    patched_quote_variant = customer_client.patch(
        f"/api/v1/cart/items/{cart_item.id}/", {"quantity": "1"}, format="json"
    )
    assert patched_quote_variant.status_code == 400
    cart_item.refresh_from_db()
    assert cart_item.effective_quantity == item.quantity
