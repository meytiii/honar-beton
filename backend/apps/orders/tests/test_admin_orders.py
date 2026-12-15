from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import AuditLog
from apps.catalog.tests.helpers import client_for
from apps.orders.models import Order, OrderItem

from .helpers import add_cart_item, make_variant, post_order

pytestmark = pytest.mark.django_db


def _create_order(client, key, variant, quantity, **kwargs):
    assert add_cart_item(client, variant, quantity).status_code == 201
    response = post_order(client, key=key, **kwargs)
    assert response.status_code == 201, response.content
    return response.json()


def test_admin_order_list_retrieve_filters_and_rbac(
    customer_client, other_client, admin_client, order_operator, content_manager, category
):
    fixed = make_variant(category, sku="ADM-SKU-1", fixed_price=100000)
    order = _create_order(customer_client, "adm-list-1", fixed, 1)
    order_number = order["order_number"]
    _create_order(other_client, "adm-list-2", fixed, 2)

    list_url = "/api/v1/admin/orders/"
    assert APIClient().get(list_url).status_code == 401
    assert customer_client.get(list_url).status_code == 403
    assert client_for(content_manager).get(list_url).status_code == 403
    operator_list = client_for(order_operator).get(list_url)
    assert operator_list.status_code == 200
    assert len(operator_list.json()) == 2
    assert admin_client.get(list_url).status_code == 200

    filtered = admin_client.get(list_url, {"status": "AWAITING_CONTRACT_ACCEPTANCE"})
    assert filtered.status_code == 200
    assert len(filtered.json()) == 2
    none_status = admin_client.get(list_url, {"status": "COMPLETED"})
    assert none_status.status_code == 200
    assert none_status.json() == []
    invalid_status = admin_client.get(list_url, {"status": "BOGUS"})
    assert invalid_status.status_code == 400
    assert invalid_status.json()["error"]["code"] == "VALIDATION_ERROR"

    by_number = admin_client.get(list_url, {"search": order_number})
    assert [item["order_number"] for item in by_number.json()] == [order_number]
    by_sku = admin_client.get(list_url, {"search": "ADM-SKU-1"})
    assert len(by_sku.json()) == 2
    by_phone = admin_client.get(list_url, {"search": "+989150000001"})
    assert [item["order_number"] for item in by_phone.json()] == [order_number]

    detail_url = f"/api/v1/admin/orders/{order_number}/"
    assert APIClient().get(detail_url).status_code == 401
    assert customer_client.get(detail_url).status_code == 403
    detail = admin_client.get(detail_url)
    assert detail.status_code == 200
    assert detail.json()["order_number"] == order_number
    assert len(detail.json()["items"]) == 1
    assert admin_client.get("/api/v1/admin/orders/HB-0000-0000/").status_code == 404


def test_order_status_completion_and_cancellation_rules_with_audit(
    customer_client, admin_client, order_operator, category
):
    fixed = make_variant(category, sku="ADM-STATUS", fixed_price=100000)
    order = _create_order(customer_client, "adm-status-1", fixed, 2)
    order_number = order["order_number"]
    url = f"/api/v1/admin/orders/{order_number}/status/"
    operator_client = client_for(order_operator)

    assert APIClient().patch(url, {"status": "CANCELLED"}, format="json").status_code == 401
    assert customer_client.patch(url, {"status": "CANCELLED"}, format="json").status_code == 403

    invalid_target = operator_client.patch(
        url, {"status": "AWAITING_DEPOSIT_PAYMENT"}, format="json"
    )
    assert invalid_target.status_code == 400
    assert invalid_target.json()["error"]["code"] == "VALIDATION_ERROR"

    early_complete = operator_client.patch(
        url, {"status": "COMPLETED"}, format="json"
    )
    assert early_complete.status_code == 409
    assert early_complete.json()["error"]["code"] == "INVALID_STATE_TRANSITION"
    assert Order.objects.get(order_number=order_number).status == "AWAITING_CONTRACT_ACCEPTANCE"

    cancelled = operator_client.patch(url, {"status": "CANCELLED"}, format="json")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"
    log = AuditLog.objects.get(action="order.update_status")
    assert log.actor == order_operator
    assert log.changes["before"]["status"] == "AWAITING_CONTRACT_ACCEPTANCE"
    assert log.changes["after"]["status"] == "CANCELLED"

    terminal = admin_client.patch(url, {"status": "CANCELLED"}, format="json")
    assert terminal.status_code == 409
    terminal_complete = admin_client.patch(url, {"status": "COMPLETED"}, format="json")
    assert terminal_complete.status_code == 409

    second = _create_order(customer_client, "adm-status-2", fixed, 1)
    second_number = second["order_number"]
    second_url = f"/api/v1/admin/orders/{second_number}/status/"
    Order.objects.filter(order_number=second_number).update(
        status=Order.Status.DEPOSIT_PAID_IN_PROGRESS
    )
    unpaid_complete = admin_client.patch(
        second_url, {"status": "COMPLETED"}, format="json"
    )
    assert unpaid_complete.status_code == 409
    assert unpaid_complete.json()["error"]["code"] == "INVALID_STATE_TRANSITION"
    assert "remaining_balance" in unpaid_complete.json()["error"]["details"]

    Order.objects.filter(order_number=second_number).update(
        paid_amount=100000, remaining_balance=0
    )
    completed = admin_client.patch(second_url, {"status": "COMPLETED"}, format="json")
    assert completed.status_code == 200
    assert completed.json()["status"] == "COMPLETED"
    assert AuditLog.objects.filter(action="order.update_status").count() == 2

    cancel_completed = admin_client.patch(
        second_url, {"status": "CANCELLED"}, format="json"
    )
    assert cancel_completed.status_code == 409


def test_post_deposit_revision_updates_totals_preserves_deposit_and_logs(
    customer_client, admin_client, sales_manager, order_operator, category
):
    variant_a = make_variant(
        category, sku="REV-A", fixed_price=100000, variant_name="تیپ A"
    )
    variant_b = make_variant(
        category,
        sku="REV-B",
        fixed_price=50000,
        allow_decimal=True,
        package_step="1.200",
        variant_name="تیپ B",
    )
    quote_variant = make_variant(category, sku="REV-Q", pricing_type="QUOTE")
    order = _create_order(
        customer_client,
        "rev-order-1",
        variant_a,
        2,
        shipping_method="COMPANY_DELIVERY",
        shipping_address={"city": "تهران"},
    )
    order_number = order["order_number"]
    shipped = admin_client.post(
        f"/api/v1/admin/orders/{order_number}/set-shipping/",
        {"shipping_cost": 50000},
        format="json",
    )
    assert shipped.status_code == 200
    assert shipped.json()["total_amount"] == 250000
    assert shipped.json()["deposit_amount"] == 12500
    item_a_id = shipped.json()["items"][0]["id"]

    revise_url = f"/api/v1/admin/orders/{order_number}/revise-items/"

    not_deposit_paid = admin_client.post(
        revise_url,
        {"reason": "تست", "items": [{"item_id": item_a_id, "quantity": "3"}]},
        format="json",
    )
    assert not_deposit_paid.status_code == 409
    assert not_deposit_paid.json()["error"]["code"] == "INVALID_STATE_TRANSITION"

    Order.objects.filter(order_number=order_number).update(
        status=Order.Status.DEPOSIT_PAID_IN_PROGRESS,
        paid_amount=12500,
        remaining_balance=237500,
    )

    assert (
        APIClient()
        .post(revise_url, {"reason": "x", "items": []}, format="json")
        .status_code
        == 401
    )
    assert (
        customer_client.post(
            revise_url, {"reason": "x", "items": []}, format="json"
        ).status_code
        == 403
    )
    operator_attempt = client_for(order_operator).post(
        revise_url,
        {"reason": "تست", "items": [{"item_id": item_a_id, "quantity": "3"}]},
        format="json",
    )
    assert operator_attempt.status_code == 403
    assert operator_attempt.json()["error"]["code"] == "PERMISSION_DENIED"

    no_reason = admin_client.post(
        revise_url,
        {"reason": "   ", "items": [{"item_id": item_a_id, "quantity": "3"}]},
        format="json",
    )
    assert no_reason.status_code == 400
    assert no_reason.json()["error"]["code"] == "VALIDATION_ERROR"
    blank_reason = admin_client.post(
        revise_url,
        {"reason": "", "items": [{"item_id": item_a_id, "quantity": "3"}]},
        format="json",
    )
    assert blank_reason.status_code == 400
    no_changes = admin_client.post(
        revise_url, {"reason": "بدون تغییر"}, format="json"
    )
    assert no_changes.status_code == 400
    unknown_item = admin_client.post(
        revise_url,
        {
            "reason": "خطا",
            "items": [
                {
                    "item_id": "00000000-0000-0000-0000-000000000000",
                    "quantity": "1",
                }
            ],
        },
        format="json",
    )
    assert unknown_item.status_code == 400
    quote_add = admin_client.post(
        revise_url,
        {
            "reason": "افزودن استعلامی",
            "add_items": [{"variant_id": str(quote_variant.id), "quantity": "1"}],
        },
        format="json",
    )
    assert quote_add.status_code == 400

    revised = admin_client.post(
        revise_url,
        {
            "reason": "افزایش مقدار و افزودن آیتم",
            "items": [{"item_id": item_a_id, "quantity": "3"}],
            "add_items": [{"variant_id": str(variant_b.id), "quantity": "2.5"}],
        },
        format="json",
    )
    assert revised.status_code == 200, revised.content
    body = revised.json()
    items_by_sku = {item["sku_snapshot"]: item for item in body["items"]}
    assert items_by_sku["REV-A"]["quantity"] == "3.000"
    assert items_by_sku["REV-A"]["line_total"] == 300000
    assert items_by_sku["REV-B"]["quantity"] == "3.600"
    assert items_by_sku["REV-B"]["unit_price"] == 50000
    assert items_by_sku["REV-B"]["line_total"] == 180000
    assert body["items_subtotal"] == 480000
    assert body["shipping_cost"] == 50000
    assert body["total_amount"] == 530000
    assert body["deposit_amount"] == 12500
    assert body["remaining_balance"] == 517500
    assert len(body["revisions"]) == 1
    revision = body["revisions"][0]
    assert revision["reason"] == "افزایش مقدار و افزودن آیتم"
    assert revision["edited_by"] == str(sales_manager.id)
    assert len(revision["previous_snapshot"]["items"]) == 1
    assert revision["previous_snapshot"]["items"][0]["quantity"] == "2.000"
    assert revision["previous_snapshot"]["total_amount"] == 250000
    assert len(revision["new_snapshot"]["items"]) == 2
    assert revision["new_snapshot"]["total_amount"] == 530000
    assert revision["new_snapshot"]["remaining_balance"] == 517500

    audit = AuditLog.objects.get(action="order.revise_items")
    assert audit.actor == sales_manager
    assert audit.entity_type == "Order"
    assert audit.changes["before"]["total_amount"] == 250000
    assert audit.changes["after"]["total_amount"] == 530000

    item_b_id = items_by_sku["REV-B"]["id"]
    removed = admin_client.post(
        revise_url,
        {"reason": "حذف آیتم افزوده", "remove_item_ids": [item_b_id]},
        format="json",
    )
    assert removed.status_code == 200
    removed_body = removed.json()
    assert len(removed_body["items"]) == 1
    assert removed_body["items"][0]["sku_snapshot"] == "REV-A"
    assert removed_body["items_subtotal"] == 300000
    assert removed_body["total_amount"] == 350000
    assert removed_body["deposit_amount"] == 12500
    assert removed_body["remaining_balance"] == 337500
    assert len(removed_body["revisions"]) == 2

    remove_last = admin_client.post(
        revise_url,
        {"reason": "حذف همه", "remove_item_ids": [item_a_id]},
        format="json",
    )
    assert remove_last.status_code == 400
    assert remove_last.json()["error"]["code"] == "VALIDATION_ERROR"
    assert OrderItem.objects.filter(order__order_number=order_number).count() == 1
