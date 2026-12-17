import pytest
from django.test import override_settings

from apps.billing.models import PaymentRecord
from apps.orders.models import Order, OrderItem
from apps.orders.tests.helpers import make_variant

from .helpers import (
    accept_contract,
    gateway_callback,
    key,
    make_order,
    pay_deposit,
)

pytestmark = pytest.mark.django_db


def test_deposit_initiation_requirements_amount_and_idempotency(
    customer_client, other_client, category
):
    variant = make_variant(category, sku="DEP-AMT", fixed_price=333333)
    order = make_order(customer_client, variant, 3)
    order_number = order["order_number"]
    assert order["items_subtotal"] == 999999
    assert order["deposit_amount"] == 50000
    pay_url = f"/api/v1/orders/{order_number}/pay-deposit/"

    before_contract = pay_deposit(customer_client, order_number)
    assert before_contract.status_code == 409
    assert before_contract.json()["error"]["code"] == "INVALID_STATE_TRANSITION"
    assert PaymentRecord.objects.count() == 0
    from rest_framework.test import APIClient

    assert (
        APIClient().post(pay_url, format="json", HTTP_IDEMPOTENCY_KEY="anon").status_code
        == 401
    )

    accepted = accept_contract(customer_client, order_number)
    assert accepted.status_code == 201
    assert accepted.json()["contract_total_snapshot"] == 999999
    assert accepted.json()["deposit_amount_snapshot"] == 50000

    missing_key = customer_client.post(pay_url, format="json")
    assert missing_key.status_code == 400
    assert missing_key.json()["error"]["code"] == "IDEMPOTENCY_KEY_REQUIRED"
    assert PaymentRecord.objects.count() == 0

    assert other_client.post(
        pay_url, format="json", HTTP_IDEMPOTENCY_KEY=key("other")
    ).status_code == 404

    first = customer_client.post(
        pay_url, format="json", HTTP_IDEMPOTENCY_KEY="dep-idem-1"
    )
    assert first.status_code == 201, first.content
    body = first.json()
    assert body["amount"] == 50000
    assert body["order_number"] == order_number
    assert body["status"] == "PENDING"
    assert body["gateway_name"] == "mock"
    assert body["authority"].startswith("MOCK")
    assert body["authority"] in body["redirect_url"]
    assert body["created"] is True
    payment = PaymentRecord.objects.get(pk=body["payment_id"])
    assert payment.payment_type == PaymentRecord.PaymentType.ONLINE_DEPOSIT
    assert payment.status == PaymentRecord.Status.PENDING
    assert payment.amount == 50000
    assert payment.gateway_name == "mock"
    assert payment.gateway_authority == body["authority"]
    assert payment.recorded_by_id is None
    assert payment.paid_at is None

    replay = customer_client.post(
        pay_url, format="json", HTTP_IDEMPOTENCY_KEY="dep-idem-1"
    )
    assert replay.status_code == 201
    assert replay.headers.get("Idempotent-Replayed") == "true"
    assert replay.json()["payment_id"] == body["payment_id"]
    assert replay.json()["authority"] == body["authority"]
    assert PaymentRecord.objects.count() == 1

    conflict = customer_client.post(
        pay_url,
        {"note": "different"},
        format="json",
        HTTP_IDEMPOTENCY_KEY="dep-idem-1",
    )
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"

    reused = customer_client.post(
        pay_url, format="json", HTTP_IDEMPOTENCY_KEY=key("dep-new")
    )
    assert reused.status_code == 200
    assert reused.json()["created"] is False
    assert reused.json()["payment_id"] == body["payment_id"]
    assert reused.json()["authority"] == body["authority"]
    assert PaymentRecord.objects.count() == 1


def test_deposit_is_exact_five_percent_with_rounding_and_shipping(
    customer_client, admin_client, category
):
    variant = make_variant(category, sku="DEP-ROUND", fixed_price=123457)
    pickup = make_order(customer_client, variant, 1)
    pickup_number = pickup["order_number"]
    assert pickup["items_subtotal"] == 123457
    assert pickup["deposit_amount"] == 6173
    accepted = accept_contract(customer_client, pickup_number)
    assert accepted.status_code == 201
    assert accepted.json()["deposit_amount_snapshot"] == 6173
    initiated = pay_deposit(customer_client, pickup_number)
    assert initiated.status_code == 201
    assert initiated.json()["amount"] == 6173
    assert PaymentRecord.objects.get(pk=initiated.json()["payment_id"]).amount == 6173

    delivery = make_order(
        customer_client,
        variant,
        1,
        shipping_method="COMPANY_DELIVERY",
        shipping_address={"city": "تهران"},
    )
    delivery_number = delivery["order_number"]
    shipped = admin_client.post(
        f"/api/v1/admin/orders/{delivery_number}/set-shipping/",
        {"shipping_cost": 33333},
        format="json",
    )
    assert shipped.status_code == 200
    assert shipped.json()["total_amount"] == 156790
    assert shipped.json()["deposit_amount"] == 7840
    accepted_delivery = accept_contract(customer_client, delivery_number)
    assert accepted_delivery.status_code == 201
    assert accepted_delivery.json()["contract_total_snapshot"] == 156790
    assert accepted_delivery.json()["deposit_amount_snapshot"] == 7840
    initiated_delivery = pay_deposit(customer_client, delivery_number)
    assert initiated_delivery.status_code == 201
    assert initiated_delivery.json()["amount"] == 7840


def test_quote_expiry_after_contract_acceptance_blocks_deposit(
    customer, customer_client, sales_manager, category
):
    from apps.orders.tests.helpers import make_quoted_item, post_order

    variant = make_variant(category, sku="DEP-QEXP", pricing_type="QUOTE")
    quote, item = make_quoted_item(
        sales_manager, customer, variant, quantity="1", price=150000
    )
    assert (
        customer_client.post(
            f"/api/v1/quotes/{quote.id}/items/{item.id}/decide/",
            {"decision": "ACCEPT"},
            format="json",
        ).status_code
        == 200
    )
    order_response = post_order(customer_client, key="dep-qexp-order")
    assert order_response.status_code == 201
    order_number = order_response.json()["order_number"]
    accepted = accept_contract(customer_client, order_number)
    assert accepted.status_code == 201
    assert accepted.json()["deposit_amount_snapshot"] == 7500
    assert (
        Order.objects.get(order_number=order_number).status
        == Order.Status.AWAITING_DEPOSIT_PAYMENT
    )

    from datetime import timedelta

    from django.utils import timezone

    OrderItem.objects.filter(order__order_number=order_number).update(
        quote_expires_at=timezone.now() - timedelta(seconds=1)
    )
    blocked = pay_deposit(customer_client, order_number)
    assert blocked.status_code == 409
    assert blocked.json()["error"]["code"] == "CHECKOUT_LOCKED"
    assert any(
        "منقضی" in blocker
        for blocker in blocked.json()["error"]["details"]["blockers"]
    )
    assert PaymentRecord.objects.count() == 0
    assert (
        Order.objects.get(order_number=order_number).status
        == Order.Status.AWAITING_DEPOSIT_PAYMENT
    )
    removed = customer_client.post(
        f"/api/v1/orders/{order_number}/items/{OrderItem.objects.get(order__order_number=order_number).id}/remove-expired/",
        format="json",
    )
    assert removed.status_code == 409
    assert removed.json()["error"]["code"] == "INVALID_STATE_TRANSITION"


def test_gateway_callback_verifies_transitions_and_double_callback_is_idempotent(
    customer, customer_client, category, sms_provider
):
    from apps.notifications.models import Notification

    variant = make_variant(category, sku="DEP-CB", fixed_price=100000)
    order = make_order(customer_client, variant, 2)
    order_number = order["order_number"]
    assert accept_contract(customer_client, order_number).status_code == 201
    initiated = pay_deposit(customer_client, order_number)
    assert initiated.status_code == 201
    authority = initiated.json()["authority"]
    payment_id = initiated.json()["payment_id"]

    callback = gateway_callback(authority, "OK", method="get")
    assert callback.status_code == 200, callback.content
    body = callback.json()
    assert body["success"] is True
    assert body["already_processed"] is False
    assert body["already_verified"] is False
    assert body["payment_id"] == payment_id
    assert body["payment_status"] == "VERIFIED"
    assert body["reference_number"].startswith("MOCKREF-")
    assert body["amount"] == 10000
    assert body["order_number"] == order_number
    assert body["order_status"] == "DEPOSIT_PAID_IN_PROGRESS"
    assert body["paid_amount"] == 10000
    assert body["remaining_balance"] == 190000

    payment = PaymentRecord.objects.get(pk=payment_id)
    assert payment.status == PaymentRecord.Status.VERIFIED
    assert payment.reference_number == body["reference_number"]
    assert payment.paid_at is not None
    assert payment.amount == 10000
    order_row = Order.objects.get(order_number=order_number)
    assert order_row.status == Order.Status.DEPOSIT_PAID_IN_PROGRESS
    assert order_row.paid_amount == 10000
    assert order_row.remaining_balance == 190000

    notifications = Notification.objects.filter(
        user=customer, title="پرداخت بیعانه تأیید شد"
    )
    assert notifications.count() == 1
    notification = notifications.get()
    assert notification.payload["type"] == "deposit_verified"
    assert notification.payload["order_number"] == order_number
    assert notification.payload["payment_id"] == payment_id
    assert notification.payload["amount"] == 10000
    assert len(sms_provider.messages) == 1
    assert sms_provider.messages[0][0] == customer.phone_number
    assert order_number in sms_provider.messages[0][1]

    replay = gateway_callback(authority, "OK", method="post")
    assert replay.status_code == 200
    replay_body = replay.json()
    assert replay_body["success"] is True
    assert replay_body["already_processed"] is True
    assert replay_body["already_verified"] is True
    assert replay_body["paid_amount"] == 10000
    assert replay_body["remaining_balance"] == 190000
    order_row.refresh_from_db()
    assert order_row.paid_amount == 10000
    assert order_row.remaining_balance == 190000
    assert PaymentRecord.objects.count() == 1
    assert Notification.objects.filter(user=customer).count() == 1
    assert len(sms_provider.messages) == 1

    history = customer_client.get(f"/api/v1/orders/{order_number}/payments/")
    assert history.status_code == 200
    history_body = history.json()
    assert history_body["order_number"] == order_number
    assert history_body["total_amount"] == 200000
    assert history_body["deposit_amount"] == 10000
    assert history_body["paid_amount"] == 10000
    assert history_body["remaining_balance"] == 190000
    assert len(history_body["payments"]) == 1
    assert history_body["payments"][0]["payment_type"] == "ONLINE_DEPOSIT"
    assert history_body["payments"][0]["status"] == "VERIFIED"
    assert history_body["payments"][0]["amount"] == 10000

    detail = customer_client.get(f"/api/v1/orders/{order_number}/")
    assert detail.status_code == 200
    detail_body = detail.json()
    assert detail_body["contract"]["deposit_amount_snapshot"] == 10000
    assert len(detail_body["payments"]) == 1
    assert detail_body["payments"][0]["status"] == "VERIFIED"

    assert gateway_callback("UNKNOWN-AUTHORITY", "OK").status_code == 404
    assert gateway_callback("", "OK").status_code == 400


def test_gateway_callback_failure_paths_and_retry(
    customer_client, category, sms_provider
):
    from apps.billing.gateways import MockZarinpalGateway
    from apps.notifications.models import Notification

    variant = make_variant(category, sku="DEP-FAIL", fixed_price=100000)
    order = make_order(customer_client, variant, 2)
    order_number = order["order_number"]
    assert accept_contract(customer_client, order_number).status_code == 201
    first = pay_deposit(customer_client, order_number)
    assert first.status_code == 201
    first_authority = first.json()["authority"]
    first_payment_id = first.json()["payment_id"]

    cancelled = gateway_callback(first_authority, "NOK", method="get")
    assert cancelled.status_code == 200
    assert cancelled.json()["success"] is False
    assert cancelled.json()["payment_status"] == "FAILED"
    assert cancelled.json()["order_status"] == "AWAITING_DEPOSIT_PAYMENT"
    assert cancelled.json()["paid_amount"] == 0
    assert cancelled.json()["remaining_balance"] == 200000
    assert PaymentRecord.objects.get(pk=first_payment_id).status == "FAILED"
    order_row = Order.objects.get(order_number=order_number)
    assert order_row.status == Order.Status.AWAITING_DEPOSIT_PAYMENT
    assert order_row.paid_amount == 0
    assert order_row.remaining_balance == 200000

    repeat_failed = gateway_callback(first_authority, "OK", method="get")
    assert repeat_failed.status_code == 200
    assert repeat_failed.json()["success"] is False
    assert repeat_failed.json()["already_processed"] is True
    assert order_row.paid_amount == 0
    assert Notification.objects.filter(user__orders=order_row).count() == 0
    assert sms_provider.messages == []

    retried = pay_deposit(customer_client, order_number)
    assert retried.status_code == 201
    assert retried.json()["created"] is True
    assert retried.json()["payment_id"] != first_payment_id
    assert retried.json()["authority"] != first_authority
    assert PaymentRecord.objects.filter(order=order_row).count() == 2

    MockZarinpalGateway.fail_next_verify = True
    verify_failure = gateway_callback(retried.json()["authority"], "OK")
    assert verify_failure.status_code == 200
    assert verify_failure.json()["success"] is False
    assert verify_failure.json()["payment_status"] == "FAILED"
    order_row.refresh_from_db()
    assert order_row.status == Order.Status.AWAITING_DEPOSIT_PAYMENT
    assert order_row.paid_amount == 0

    final = pay_deposit(customer_client, order_number)
    assert final.status_code == 201
    success = gateway_callback(final.json()["authority"], "OK")
    assert success.status_code == 200
    assert success.json()["success"] is True
    order_row.refresh_from_db()
    assert order_row.status == Order.Status.DEPOSIT_PAID_IN_PROGRESS
    assert order_row.paid_amount == 10000
    assert order_row.remaining_balance == 190000
    assert (
        PaymentRecord.objects.filter(
            order=order_row, status=PaymentRecord.Status.VERIFIED
        ).count()
        == 1
    )
    assert Notification.objects.filter(user__orders=order_row).count() == 1
    assert len(sms_provider.messages) == 1


@override_settings(PAYMENT_CALLBACK_FRONTEND_URL="https://frontend.honar.test/")
def test_gateway_get_callback_redirects_to_frontend_when_configured(
    customer_client, category
):
    variant = make_variant(category, sku="DEP-REDIR", fixed_price=100000)
    order = make_order(customer_client, variant, 2)
    order_number = order["order_number"]
    assert accept_contract(customer_client, order_number).status_code == 201
    initiated = pay_deposit(customer_client, order_number)
    assert initiated.status_code == 201
    authority = initiated.json()["authority"]

    redirected = gateway_callback(authority, "OK", method="get")
    assert redirected.status_code == 302
    assert (
        redirected["Location"]
        == f"https://frontend.honar.test/account/orders/{order_number}?payment=success"
    )
    payment = PaymentRecord.objects.get(gateway_authority=authority)
    assert payment.status == PaymentRecord.Status.VERIFIED
    order_row = Order.objects.get(order_number=order_number)
    assert order_row.status == Order.Status.DEPOSIT_PAID_IN_PROGRESS
    assert order_row.paid_amount == 10000

    second = make_order(customer_client, variant, 2)
    second_number = second["order_number"]
    assert accept_contract(customer_client, second_number).status_code == 201
    second_initiated = pay_deposit(customer_client, second_number)
    assert second_initiated.status_code == 201
    posted = gateway_callback(second_initiated.json()["authority"], "OK", method="post")
    assert posted.status_code == 200
    assert posted.json()["success"] is True
    assert posted.json()["order_number"] == second_number


@override_settings(PAYMENT_CALLBACK_FRONTEND_URL="https://frontend.honar.test")
def test_gateway_get_callback_redirects_failures_and_keeps_errors_json(
    customer_client, category
):
    variant = make_variant(category, sku="DEP-REDIR-FAIL", fixed_price=100000)
    order = make_order(customer_client, variant, 2)
    order_number = order["order_number"]
    assert accept_contract(customer_client, order_number).status_code == 201
    initiated = pay_deposit(customer_client, order_number)
    assert initiated.status_code == 201
    authority = initiated.json()["authority"]

    failed = gateway_callback(authority, "NOK", method="get")
    assert failed.status_code == 302
    assert (
        failed["Location"]
        == f"https://frontend.honar.test/account/orders/{order_number}?payment=failed"
    )
    assert (
        PaymentRecord.objects.get(gateway_authority=authority).status
        == PaymentRecord.Status.FAILED
    )

    unknown = gateway_callback("UNKNOWN-AUTHORITY", "OK", method="get")
    assert unknown.status_code == 404
    assert unknown.json()["error"]["code"] == "NOT_FOUND"


@override_settings(PAYMENT_CALLBACK_FRONTEND_URL="")
def test_gateway_get_callback_returns_json_when_frontend_url_unset(
    customer_client, category
):
    variant = make_variant(category, sku="DEP-CB-JSON", fixed_price=100000)
    order = make_order(customer_client, variant, 2)
    order_number = order["order_number"]
    assert accept_contract(customer_client, order_number).status_code == 201
    initiated = pay_deposit(customer_client, order_number)
    assert initiated.status_code == 201

    response = gateway_callback(initiated.json()["authority"], "OK", method="get")
    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["order_status"] == "DEPOSIT_PAID_IN_PROGRESS"
