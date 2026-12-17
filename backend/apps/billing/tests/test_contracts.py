import pytest
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.test import APIClient

from apps.billing.models import ContractSnapshot
from apps.catalog.tests.helpers import client_for, make_customer
from apps.orders import services as order_services
from apps.orders.models import Order, OrderItem, OrderRevisionLog
from apps.orders.tests.helpers import make_variant

from .helpers import (
    accept_contract,
    deposit_paid_order,
    gateway_callback,
    key,
    make_order,
)

pytestmark = pytest.mark.django_db


def test_contract_preview_acceptance_snapshot_and_export(
    customer, customer_client, other_client, category, monkeypatch
):
    variant = make_variant(
        category,
        sku="CON-A",
        fixed_price=100000,
        product_name="سیمان تیپ ۲",
        variant_name="پاکتی",
    )
    order = make_order(customer_client, variant, 2)
    order_number = order["order_number"]
    preview_url = f"/api/v1/orders/{order_number}/contract-preview/"
    contract_url = f"/api/v1/orders/{order_number}/contract/"
    accept_url = f"/api/v1/orders/{order_number}/accept-contract/"

    assert APIClient().get(preview_url).status_code == 401
    assert other_client.get(preview_url).status_code == 404
    assert customer_client.get(contract_url).status_code == 404

    preview = customer_client.get(preview_url)
    assert preview.status_code == 200
    preview_body = preview.json()
    assert preview_body["order_number"] == order_number
    html = preview_body["html"]
    assert "قرارداد فروش" in html
    assert order_number in html
    assert customer.phone_number in html
    assert "سیمان تیپ ۲" in html
    assert "200,000" in html
    assert "10,000" in html
    assert preview_body["contract_data"]["items"][0]["sku"] == "CON-A"
    assert preview_body["contract_data"]["total_amount"] == 200000
    assert preview_body["contract_data"]["deposit_amount"] == 10000
    assert ContractSnapshot.objects.count() == 0

    assert APIClient().post(accept_url).status_code == 401
    assert other_client.post(
        accept_url, format="json", HTTP_IDEMPOTENCY_KEY=key("other-accept")
    ).status_code == 404
    accepted = customer_client.post(
        accept_url,
        format="json",
        HTTP_USER_AGENT="TestBrowser/1.0",
        HTTP_IDEMPOTENCY_KEY="con-accept-1",
    )
    assert accepted.status_code == 201, accepted.content
    body = accepted.json()
    assert body["contract_total_snapshot"] == 200000
    assert body["deposit_amount_snapshot"] == 10000
    assert body["accepted_by"] == str(customer.id)
    assert body["accepted_at"] is not None
    assert body["acceptor_ip"] == "127.0.0.1"
    assert body["acceptor_user_agent"] == "TestBrowser/1.0"
    assert body["contract_data"]["items"][0]["quantity"] == "2.000"
    assert body["contract_data"]["customer"]["phone_number"] == customer.phone_number
    assert "200,000" in body["rendered_content_html"]
    assert "10,000" in body["rendered_content_html"]

    order_row = Order.objects.get(order_number=order_number)
    assert order_row.status == Order.Status.AWAITING_DEPOSIT_PAYMENT
    contract = ContractSnapshot.objects.get(pk=body["id"])
    assert contract.order_id == order_row.id
    assert contract.acceptor_ip is not None

    repeat = customer_client.post(
        accept_url, format="json", HTTP_IDEMPOTENCY_KEY="con-accept-repeat"
    )
    assert repeat.status_code == 409
    assert repeat.json()["error"]["code"] == "INVALID_STATE_TRANSITION"

    related = customer_client.get(contract_url)
    assert related.status_code == 200
    related_body = related.json()
    assert related_body["export_url"] is None
    assert related_body["export_expires_in"] is None
    assert related_body["contract"]["id"] == body["id"]
    assert related_body["contract"]["rendered_content_html"] == body[
        "rendered_content_html"
    ]
    assert other_client.get(contract_url).status_code == 404
    assert APIClient().get(contract_url).status_code == 401

    uploaded = []

    def fake_upload(file_key, content, content_type="application/octet-stream"):
        uploaded.append((file_key, content, content_type))
        return file_key

    monkeypatch.setattr("apps.core.storage.upload_private_file", fake_upload)
    exported = customer_client.get(contract_url, {"export": "true"})
    assert exported.status_code == 200
    exported_body = exported.json()
    assert exported_body["export_expires_in"] == 900
    export_url = exported_body["export_url"]
    assert "X-Amz-Signature=" in export_url
    assert "X-Amz-Expires=900" in export_url
    assert f"contracts/{order_number}/{body['id']}.html" in export_url
    assert len(uploaded) == 1
    object_key, content, content_type = uploaded[0]
    assert object_key == f"contracts/{order_number}/{body['id']}.html"
    assert content == body["rendered_content_html"]
    assert content_type == "text/html; charset=utf-8"

    with pytest.raises(DjangoValidationError):
        contract.save()
    with pytest.raises(DjangoValidationError):
        contract.delete()
    with pytest.raises(TypeError):
        ContractSnapshot.objects.filter(pk=contract.pk).update(
            contract_total_snapshot=1
        )
    with pytest.raises(TypeError):
        ContractSnapshot.objects.filter(pk=contract.pk).delete()
    assert ContractSnapshot.objects.get(pk=contract.pk).contract_total_snapshot == 200000


def test_contract_acceptance_blocked_by_expired_quote_and_missing_shipping(
    customer, customer_client, admin_client, sales_manager, category
):
    quote_variant = make_variant(category, sku="CON-Q", pricing_type="QUOTE")
    from apps.orders.tests.helpers import add_cart_item, make_quoted_item, post_order

    quote, quote_item = make_quoted_item(
        sales_manager, customer, quote_variant, quantity="1", price=150000
    )
    accepted_quote = customer_client.post(
        f"/api/v1/quotes/{quote.id}/items/{quote_item.id}/decide/",
        {"decision": "ACCEPT"},
        format="json",
    )
    assert accepted_quote.status_code == 200
    quote_order = post_order(customer_client, key="con-exp-order")
    assert quote_order.status_code == 201
    quote_order_number = quote_order.json()["order_number"]
    from datetime import timedelta

    from django.utils import timezone

    OrderItem.objects.filter(order__order_number=quote_order_number).update(
        quote_expires_at=timezone.now() - timedelta(minutes=1)
    )
    blocked = accept_contract(customer_client, quote_order_number)
    assert blocked.status_code == 409
    assert blocked.json()["error"]["code"] == "CHECKOUT_LOCKED"
    assert blocked.json()["error"]["details"]["blockers"]
    assert ContractSnapshot.objects.count() == 0
    assert (
        Order.objects.get(order_number=quote_order_number).status
        == Order.Status.AWAITING_CONTRACT_ACCEPTANCE
    )
    from apps.core.exceptions import CheckoutLocked

    with pytest.raises(CheckoutLocked):
        order_services.ensure_order_ready_for_deposit(
            Order.objects.get(order_number=quote_order_number)
        )

    fixed = make_variant(category, sku="CON-DELIV", fixed_price=100000)
    delivery = make_order(
        customer_client,
        fixed,
        2,
        shipping_method="COMPANY_DELIVERY",
        shipping_address={"city": "تهران", "address": "خیابان آزادی"},
    )
    delivery_number = delivery["order_number"]
    assert delivery["status"] == "AWAITING_SHIPPING_QUOTE"

    delivery_order = Order.objects.get(order_number=delivery_number)
    with pytest.raises(CheckoutLocked) as exc_info:
        order_services.ensure_order_ready_for_deposit(delivery_order)
    assert any("هزینه ارسال" in blocker for blocker in exc_info.value.details["blockers"])

    early_accept = accept_contract(customer_client, delivery_number)
    assert early_accept.status_code == 409
    assert early_accept.json()["error"]["code"] == "INVALID_STATE_TRANSITION"

    shipped = admin_client.post(
        f"/api/v1/admin/orders/{delivery_number}/set-shipping/",
        {"shipping_cost": 50000, "shipping_note": "ارسال با نیسان"},
        format="json",
    )
    assert shipped.status_code == 200
    assert shipped.json()["status"] == "AWAITING_CONTRACT_ACCEPTANCE"

    accepted = accept_contract(customer_client, delivery_number)
    assert accepted.status_code == 201, accepted.content
    body = accepted.json()
    assert body["contract_total_snapshot"] == 250000
    assert body["deposit_amount_snapshot"] == 12500
    assert body["contract_data"]["shipping"]["cost"] == 50000
    assert body["contract_data"]["shipping"]["method"] == "COMPANY_DELIVERY"
    assert body["contract_data"]["shipping"]["note"] == "ارسال با نیسان"
    assert "250,000" in body["rendered_content_html"]
    assert "12,500" in body["rendered_content_html"]
    assert (
        Order.objects.get(order_number=delivery_number).status
        == Order.Status.AWAITING_DEPOSIT_PAYMENT
    )


def test_contract_snapshot_immutable_across_post_deposit_revision(
    customer_client, admin_client, category
):
    variant = make_variant(
        category, sku="CON-REV", fixed_price=100000, variant_name="تیپ ۱"
    )
    order = make_order(
        customer_client,
        variant,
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
    item_id = shipped.json()["items"][0]["id"]

    accepted = accept_contract(customer_client, order_number)
    assert accepted.status_code == 201
    snapshot_html = accepted.json()["rendered_content_html"]
    snapshot_data = accepted.json()["contract_data"]
    contract_id = accepted.json()["id"]

    initiated = customer_client.post(
        f"/api/v1/orders/{order_number}/pay-deposit/",
        format="json",
        HTTP_IDEMPOTENCY_KEY="con-rev-deposit",
    )
    assert initiated.status_code == 201
    callback = gateway_callback(initiated.json()["authority"])
    assert callback.status_code == 200
    assert callback.json()["order_status"] == "DEPOSIT_PAID_IN_PROGRESS"

    revised = admin_client.post(
        f"/api/v1/admin/orders/{order_number}/revise-items/",
        {
            "reason": "افزایش مقدار پس از تماس تلفنی",
            "items": [{"item_id": item_id, "quantity": "3"}],
        },
        format="json",
    )
    assert revised.status_code == 200, revised.content
    revised_body = revised.json()
    assert revised_body["items_subtotal"] == 300000
    assert revised_body["total_amount"] == 350000
    assert revised_body["deposit_amount"] == 12500
    assert revised_body["paid_amount"] == 12500
    assert revised_body["remaining_balance"] == 337500
    assert OrderRevisionLog.objects.filter(order__order_number=order_number).count() == 1

    contract = ContractSnapshot.objects.get(pk=contract_id)
    assert contract.contract_total_snapshot == 250000
    assert contract.deposit_amount_snapshot == 12500
    assert contract.rendered_content_html == snapshot_html
    assert contract.contract_data == snapshot_data
    assert "250,000" in contract.rendered_content_html
    assert "350,000" not in contract.rendered_content_html

    fetched = customer_client.get(f"/api/v1/orders/{order_number}/contract/")
    assert fetched.status_code == 200
    assert (
        fetched.json()["contract"]["rendered_content_html"] == snapshot_html
    )
    assert fetched.json()["contract"]["contract_total_snapshot"] == 250000

    current_preview = customer_client.get(
        f"/api/v1/orders/{order_number}/contract-preview/"
    )
    assert current_preview.status_code == 200
    assert "350,000" in current_preview.json()["html"]
    assert current_preview.json()["contract_data"]["items"][0]["quantity"] == "3.000"


def test_contract_acceptance_requires_idempotency_key_replays_and_detects_conflict(
    customer_client, category
):
    variant = make_variant(category, sku="CON-IDEM", fixed_price=100000)
    order = make_order(customer_client, variant, 2)
    order_number = order["order_number"]
    accept_url = f"/api/v1/orders/{order_number}/accept-contract/"
    idem_key = key("accept-idem")

    missing = customer_client.post(accept_url, format="json")
    assert missing.status_code == 400
    assert missing.json()["error"]["code"] == "IDEMPOTENCY_KEY_REQUIRED"
    assert ContractSnapshot.objects.count() == 0
    assert (
        Order.objects.get(order_number=order_number).status
        == Order.Status.AWAITING_CONTRACT_ACCEPTANCE
    )

    first = customer_client.post(
        accept_url, format="json", HTTP_IDEMPOTENCY_KEY=idem_key
    )
    assert first.status_code == 201, first.content
    first_body = first.json()

    replay = customer_client.post(
        accept_url, format="json", HTTP_IDEMPOTENCY_KEY=idem_key
    )
    assert replay.status_code == 201
    assert replay.headers.get("Idempotent-Replayed") == "true"
    assert replay.json()["id"] == first_body["id"]
    assert ContractSnapshot.objects.count() == 1

    conflict = customer_client.post(
        accept_url,
        {"unexpected": True},
        format="json",
        HTTP_IDEMPOTENCY_KEY=idem_key,
    )
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"
    assert ContractSnapshot.objects.count() == 1

    different_key = customer_client.post(
        accept_url,
        format="json",
        HTTP_IDEMPOTENCY_KEY=key("accept-new"),
    )
    assert different_key.status_code == 409
    assert different_key.json()["error"]["code"] == "INVALID_STATE_TRANSITION"


def test_contract_acceptance_requires_full_name_but_allows_missing_national_id(
    category,
):
    user = make_customer("09170000091")
    user.full_name = ""
    user.national_id = None
    user.save(update_fields=["full_name", "national_id"])
    client = client_for(user)

    variant = make_variant(category, sku="CON-PROFILE", fixed_price=100000)
    order = make_order(client, variant, 1)
    order_number = order["order_number"]
    preview_url = f"/api/v1/orders/{order_number}/contract-preview/"

    assert client.get(preview_url).status_code == 200

    blocked = accept_contract(client, order_number)
    assert blocked.status_code == 400
    assert blocked.json()["error"]["code"] == "VALIDATION_ERROR"
    assert blocked.json()["error"]["details"]["profile"]
    assert ContractSnapshot.objects.count() == 0
    assert (
        Order.objects.get(order_number=order_number).status
        == Order.Status.AWAITING_CONTRACT_ACCEPTANCE
    )

    user.full_name = "خریدار بدون کد ملی"
    user.national_id = None
    user.save(update_fields=["full_name", "national_id"])

    preview = client.get(preview_url)
    assert preview.status_code == 200
    assert "کد ملی: —" in preview.json()["html"]

    accepted = accept_contract(client, order_number)
    assert accepted.status_code == 201, accepted.content
    body = accepted.json()
    assert body["contract_data"]["customer"]["full_name"] == "خریدار بدون کد ملی"
    assert body["contract_data"]["customer"]["national_id"] == ""
    assert "کد ملی: —" in body["rendered_content_html"]
