from datetime import date, datetime, timedelta, timezone as dt_timezone

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.test import APIClient

from apps.accounts.models import AuditLog
from apps.billing.models import PaymentRecord
from apps.catalog.tests.helpers import client_for
from apps.orders.tests.helpers import add_cart_item, make_variant, post_order

from .helpers import deposit_paid_order, make_order

pytestmark = pytest.mark.django_db


def manual_url(order_number):
    return f"/api/v1/admin/orders/{order_number}/payments/manual/"


def status_url(payment_id):
    return f"/api/v1/admin/payments/{payment_id}/status/"


def test_manual_cash_and_bank_transfer_verified_immediately_with_audit_and_history(
    customer_client, other_client, admin_client, sales_manager, category
):
    variant = make_variant(category, sku="MAN-CASH", fixed_price=100000)
    order_number, deposit = deposit_paid_order(customer_client, variant, 2)

    cash = admin_client.post(
        manual_url(order_number),
        {
            "payment_type": "MANUAL_CASH",
            "amount": 50000,
            "reference_number": "CASH-REC-1",
            "notes": "پرداخت نقدی در محل",
        },
        format="json",
    )
    assert cash.status_code == 201, cash.content
    cash_body = cash.json()
    assert cash_body["payment_type"] == "MANUAL_CASH"
    assert cash_body["status"] == "VERIFIED"
    assert cash_body["amount"] == 50000
    assert cash_body["reference_number"] == "CASH-REC-1"
    assert cash_body["notes"] == "پرداخت نقدی در محل"
    assert cash_body["paid_at"] is not None
    assert cash_body["has_attachment"] is False
    assert cash_body["order_number"] == order_number

    from apps.orders.models import Order

    order = Order.objects.get(order_number=order_number)
    assert order.paid_amount == 60000
    assert order.remaining_balance == 140000

    log = AuditLog.objects.get(action="payment.record_manual")
    assert log.actor == sales_manager
    assert log.entity_type == "PaymentRecord"
    assert str(log.entity_id) == cash_body["id"]
    assert log.ip_address == "127.0.0.1"
    assert log.changes["before"]["order"]["paid_amount"] == 10000
    assert log.changes["before"]["order"]["remaining_balance"] == 190000
    assert log.changes["after"]["order"]["paid_amount"] == 60000
    assert log.changes["after"]["order"]["remaining_balance"] == 140000
    assert log.changes["after"]["payment"]["amount"] == 50000
    assert log.changes["after"]["payment"]["payment_type"] == "MANUAL_CASH"

    bank_response = admin_client.post(
        manual_url(order_number),
        {
            "payment_type": "MANUAL_BANK_TRANSFER",
            "amount": 40000,
            "reference_number": "BANK-TRACE-99",
            "paid_at": "2026-01-15T10:00:00Z",
        },
        format="json",
    )
    assert bank_response.status_code == 201, bank_response.content
    assert bank_response.json()["status"] == "VERIFIED"
    assert datetime.fromisoformat(
        bank_response.json()["paid_at"].replace("Z", "+00:00")
    ) == datetime(2026, 1, 15, 10, 0, tzinfo=dt_timezone.utc)
    order.refresh_from_db()
    assert order.paid_amount == 100000
    assert order.remaining_balance == 100000
    assert AuditLog.objects.filter(action="payment.record_manual").count() == 2

    history = customer_client.get(f"/api/v1/orders/{order_number}/payments/")
    assert history.status_code == 200
    history_body = history.json()
    assert history_body["order_number"] == order_number
    assert history_body["status"] == "DEPOSIT_PAID_IN_PROGRESS"
    assert history_body["items_subtotal"] == 200000
    assert history_body["total_amount"] == 200000
    assert history_body["deposit_amount"] == 10000
    assert history_body["paid_amount"] == 100000
    assert history_body["remaining_balance"] == 100000
    payments = history_body["payments"]
    assert len(payments) == 3
    assert [p["payment_type"] for p in payments] == [
        "ONLINE_DEPOSIT",
        "MANUAL_CASH",
        "MANUAL_BANK_TRANSFER",
    ]
    assert payments[0]["id"] == deposit["payment_id"]
    assert payments[0]["status"] == "VERIFIED"
    assert datetime.fromisoformat(
        payments[2]["paid_at"].replace("Z", "+00:00")
    ) == datetime(2026, 1, 15, 10, 0, tzinfo=dt_timezone.utc)
    assert other_client.get(f"/api/v1/orders/{order_number}/payments/").status_code == 404
    assert (
        APIClient().get(f"/api/v1/orders/{order_number}/payments/").status_code == 401
    )

    detail = customer_client.get(f"/api/v1/orders/{order_number}/")
    assert detail.status_code == 200
    assert detail.json()["contract"]["contract_total_snapshot"] == 200000
    assert len(detail.json()["payments"]) == 3
    assert detail.json()["remaining_balance"] == 100000


def test_manual_check_pending_cleared_bounced_balance_math_and_audit(
    customer_client, admin_client, category
):
    from apps.orders.models import Order

    variant = make_variant(category, sku="MAN-CHK", fixed_price=100000)
    order_number, deposit = deposit_paid_order(customer_client, variant, 2)
    order = Order.objects.get(order_number=order_number)
    assert order.paid_amount == 10000
    assert order.remaining_balance == 190000

    missing_due = admin_client.post(
        manual_url(order_number),
        {
            "payment_type": "MANUAL_CHECK",
            "amount": 100000,
            "reference_number": "CHK-1",
        },
        format="json",
    )
    assert missing_due.status_code == 400
    assert missing_due.json()["error"]["code"] == "VALIDATION_ERROR"

    due_date = (date.today() + timedelta(days=30)).isoformat()
    check = admin_client.post(
        manual_url(order_number),
        {
            "payment_type": "MANUAL_CHECK",
            "amount": 100000,
            "reference_number": "CHK-123",
            "check_due_date": due_date,
            "notes": "چک صیادی",
        },
        format="json",
    )
    assert check.status_code == 201, check.content
    check_body = check.json()
    payment_id = check_body["id"]
    assert check_body["payment_type"] == "MANUAL_CHECK"
    assert check_body["status"] == "PENDING"
    assert check_body["check_due_date"] == due_date
    assert check_body["reference_number"] == "CHK-123"
    order.refresh_from_db()
    assert order.paid_amount == 10000
    assert order.remaining_balance == 190000

    non_check_due = admin_client.post(
        manual_url(order_number),
        {
            "payment_type": "MANUAL_CASH",
            "amount": 1000,
            "check_due_date": due_date,
        },
        format="json",
    )
    assert non_check_due.status_code == 400

    for bad_payload in (
        {"payment_type": "MANUAL_CASH", "amount": 0},
        {"payment_type": "MANUAL_CASH", "amount": -5},
        {"payment_type": "ONLINE_DEPOSIT", "amount": 1000},
        {"payment_type": "MANUAL_CRYPTO", "amount": 1000},
        {
            "payment_type": "MANUAL_CASH",
            "amount": 1000,
            "status": "BOUNCED",
        },
    ):
        response = admin_client.post(
            manual_url(order_number), bad_payload, format="json"
        )
        assert response.status_code == 400, bad_payload
        assert response.json()["error"]["code"] == "VALIDATION_ERROR"

    cleared = admin_client.patch(
        status_url(payment_id), {"status": "CLEARED"}, format="json"
    )
    assert cleared.status_code == 200
    assert cleared.json()["status"] == "VERIFIED"
    order.refresh_from_db()
    assert order.paid_amount == 110000
    assert order.remaining_balance == 90000
    first_log = AuditLog.objects.get(action="payment.update_status")
    assert first_log.changes["before"]["payment"]["status"] == "PENDING"
    assert first_log.changes["before"]["order"]["remaining_balance"] == 190000
    assert first_log.changes["after"]["payment"]["status"] == "VERIFIED"
    assert first_log.changes["after"]["order"]["remaining_balance"] == 90000
    assert first_log.changes["after"]["order"]["paid_amount"] == 110000

    bounced = admin_client.patch(
        status_url(payment_id), {"status": "BOUNCED"}, format="json"
    )
    assert bounced.status_code == 200
    assert bounced.json()["status"] == "BOUNCED"
    order.refresh_from_db()
    assert order.paid_amount == 10000
    assert order.remaining_balance == 190000
    assert AuditLog.objects.filter(action="payment.update_status").count() == 2

    reverified = admin_client.patch(
        status_url(payment_id), {"status": "VERIFIED"}, format="json"
    )
    assert reverified.status_code == 200
    order.refresh_from_db()
    assert order.paid_amount == 110000
    assert order.remaining_balance == 90000
    assert AuditLog.objects.filter(action="payment.update_status").count() == 3

    same_status = admin_client.patch(
        status_url(payment_id), {"status": "VERIFIED"}, format="json"
    )
    assert same_status.status_code == 200
    assert AuditLog.objects.filter(action="payment.update_status").count() == 3

    invalid_status = admin_client.patch(
        status_url(payment_id), {"status": "FAILED"}, format="json"
    )
    assert invalid_status.status_code == 400
    assert invalid_status.json()["error"]["code"] == "VALIDATION_ERROR"

    online_attempt = admin_client.patch(
        status_url(deposit["payment_id"]), {"status": "BOUNCED"}, format="json"
    )
    assert online_attempt.status_code == 400
    assert online_attempt.json()["error"]["code"] == "VALIDATION_ERROR"

    missing = admin_client.patch(
        status_url("00000000-0000-0000-0000-000000000000"),
        {"status": "VERIFIED"},
        format="json",
    )
    assert missing.status_code == 404


def test_installments_and_balance_reflect_post_deposit_revision(
    customer_client, admin_client, category
):
    from apps.orders.models import Order

    variant = make_variant(category, sku="MAN-INST", fixed_price=100000)
    order_number, _ = deposit_paid_order(customer_client, variant, 2)
    detail = customer_client.get(f"/api/v1/orders/{order_number}/").json()
    item_id = detail["items"][0]["id"]

    revised = admin_client.post(
        f"/api/v1/admin/orders/{order_number}/revise-items/",
        {"reason": "افزایش مقدار", "items": [{"item_id": item_id, "quantity": "3"}]},
        format="json",
    )
    assert revised.status_code == 200
    assert revised.json()["total_amount"] == 300000
    assert revised.json()["paid_amount"] == 10000
    assert revised.json()["remaining_balance"] == 290000

    pending_installment = admin_client.post(
        manual_url(order_number),
        {"payment_type": "MANUAL_INSTALLMENT", "amount": 100000},
        format="json",
    )
    assert pending_installment.status_code == 201
    assert pending_installment.json()["status"] == "PENDING"
    order = Order.objects.get(order_number=order_number)
    assert order.paid_amount == 10000
    assert order.remaining_balance == 290000

    verified_installment = admin_client.post(
        manual_url(order_number),
        {
            "payment_type": "MANUAL_INSTALLMENT",
            "amount": 40000,
            "status": "VERIFIED",
            "paid_at": "2026-02-01T09:00:00Z",
        },
        format="json",
    )
    assert verified_installment.status_code == 201
    assert verified_installment.json()["status"] == "VERIFIED"

    cash = admin_client.post(
        manual_url(order_number),
        {"payment_type": "MANUAL_CASH", "amount": 30000},
        format="json",
    )
    assert cash.status_code == 201
    order.refresh_from_db()
    assert order.paid_amount == 80000
    assert order.remaining_balance == 220000
    history = customer_client.get(f"/api/v1/orders/{order_number}/payments/").json()
    assert history["total_amount"] == 300000
    assert history["paid_amount"] == 80000
    assert history["remaining_balance"] == 220000
    assert len(history["payments"]) == 4


def test_manual_payment_rbac_and_financial_overview(
    customer,
    customer_client,
    admin_client,
    sales_manager,
    order_operator,
    content_manager,
    super_admin,
    category,
):
    from apps.orders.models import Order

    variant = make_variant(category, sku="MAN-RBAC", fixed_price=100000)
    order_number, deposit = deposit_paid_order(customer_client, variant, 2)

    cancel_target = make_order(customer_client, variant, 1)
    cancelled = admin_client.patch(
        f"/api/v1/admin/orders/{cancel_target['order_number']}/status/",
        {"status": "CANCELLED"},
        format="json",
    )
    assert cancelled.status_code == 200

    unshipped = make_order(customer_client, variant, 1)
    not_deposit_paid = admin_client.post(
        manual_url(unshipped["order_number"]),
        {"payment_type": "MANUAL_CASH", "amount": 1000},
        format="json",
    )
    assert not_deposit_paid.status_code == 409
    assert not_deposit_paid.json()["error"]["code"] == "INVALID_STATE_TRANSITION"
    assert (
        admin_client.patch(
            f"/api/v1/admin/orders/{unshipped['order_number']}/status/",
            {"status": "CANCELLED"},
            format="json",
        ).status_code
        == 200
    )

    url = manual_url(order_number)
    payload = {"payment_type": "MANUAL_CASH", "amount": 10000}
    assert APIClient().post(url, payload, format="json").status_code == 401
    assert customer_client.post(url, payload, format="json").status_code == 403
    forbidden = client_for(content_manager).post(url, payload, format="json")
    assert forbidden.status_code == 403
    assert forbidden.json()["error"]["code"] == "PERMISSION_DENIED"

    operator_response = client_for(order_operator).post(url, payload, format="json")
    assert operator_response.status_code == 201
    assert operator_response.json()["status"] == "VERIFIED"
    manager_response = client_for(sales_manager).post(
        url, {"payment_type": "MANUAL_BANK_TRANSFER", "amount": 10000}, format="json"
    )
    assert manager_response.status_code == 201
    super_response = client_for(super_admin).post(url, payload, format="json")
    assert super_response.status_code == 201

    check_response = admin_client.post(
        url,
        {
            "payment_type": "MANUAL_CHECK",
            "amount": 20000,
            "check_due_date": (date.today() + timedelta(days=10)).isoformat(),
        },
        format="json",
    )
    assert check_response.status_code == 201
    check_id = check_response.json()["id"]
    order_row = Order.objects.get(order_number=order_number)
    assert order_row.paid_amount == 40000
    assert order_row.remaining_balance == 160000

    assert (
        APIClient()
        .patch(status_url(check_id), {"status": "CLEARED"}, format="json")
        .status_code
        == 401
    )
    assert (
        customer_client.patch(status_url(check_id), {"status": "CLEARED"}, format="json")
        .status_code
        == 403
    )
    assert (
        client_for(content_manager)
        .patch(status_url(check_id), {"status": "CLEARED"}, format="json")
        .status_code
        == 403
    )
    assert (
        client_for(order_operator)
        .patch(status_url(check_id), {"status": "CLEARED"}, format="json")
        .status_code
        == 200
    )
    assert (
        client_for(sales_manager)
        .patch(status_url(check_id), {"status": "BOUNCED"}, format="json")
        .status_code
        == 200
    )
    assert (
        client_for(super_admin)
        .patch(status_url(check_id), {"status": "VERIFIED"}, format="json")
        .status_code
        == 200
    )
    order_row.refresh_from_db()
    assert order_row.paid_amount == 60000
    assert order_row.remaining_balance == 140000

    overview_url = "/api/v1/admin/billing/overview/"
    assert APIClient().get(overview_url).status_code == 401
    assert customer_client.get(overview_url).status_code == 403
    assert client_for(content_manager).get(overview_url).status_code == 403
    for client in (
        client_for(order_operator),
        client_for(sales_manager),
        client_for(super_admin),
    ):
        response = client.get(overview_url)
        assert response.status_code == 200
    overview = client_for(order_operator).get(overview_url).json()
    assert overview["orders"] == {
        "count": 1,
        "cancelled_count": 2,
        "total_contract_amount": 200000,
        "total_paid_amount": 60000,
        "total_remaining_balance": 140000,
    }
    payments = overview["payments"]
    assert payments["verified_total"] == 60000
    assert payments["pending_total"] == 0
    assert payments["bounced_total"] == 0
    assert payments["failed_total"] == 0
    by_type = {entry["payment_type"]: entry for entry in payments["by_type"]}
    assert by_type["MANUAL_CASH"]["count"] == 2
    assert by_type["MANUAL_CASH"]["total_amount"] == 20000
    assert by_type["MANUAL_CASH"]["verified_amount"] == 20000
    assert by_type["MANUAL_BANK_TRANSFER"]["count"] == 1
    assert by_type["ONLINE_DEPOSIT"]["count"] == 1
    assert by_type["ONLINE_DEPOSIT"]["total_amount"] == 10000
    assert by_type["MANUAL_CHECK"]["verified_amount"] == 20000
    by_status = {entry["status"]: entry for entry in payments["by_status"]}
    assert by_status["VERIFIED"]["count"] == 5
    assert by_status["VERIFIED"]["total_amount"] == 60000

    admin_detail = admin_client.get(f"/api/v1/admin/orders/{order_number}/")
    assert admin_detail.status_code == 200
    assert admin_detail.json()["contract"]["deposit_amount_snapshot"] == 10000
    assert len(admin_detail.json()["payments"]) == 5
    assert (
        admin_client.post(
            "/api/v1/admin/orders/HB-0000-0000/payments/manual/",
            {"payment_type": "MANUAL_CASH", "amount": 1000},
            format="json",
        ).status_code
        == 404
    )


def test_manual_payment_attachment_upload_and_receipt_signed_url_permissions(
    customer,
    customer_client,
    other_client,
    admin_client,
    order_operator,
    content_manager,
    category,
    monkeypatch,
):
    variant = make_variant(category, sku="MAN-FILE", fixed_price=100000)
    order_number, deposit = deposit_paid_order(customer_client, variant, 2)
    uploaded = []

    def fake_upload(file_key, content, content_type="application/octet-stream"):
        uploaded.append((file_key, content, content_type))
        return file_key

    monkeypatch.setattr("apps.core.storage.upload_private_file", fake_upload)
    due_date = (date.today() + timedelta(days=15)).isoformat()
    response = admin_client.post(
        manual_url(order_number),
        {
            "payment_type": "MANUAL_CHECK",
            "amount": 50000,
            "reference_number": "CHK-SCAN-1",
            "check_due_date": due_date,
            "attachment": SimpleUploadedFile(
                "check.png", b"PNGDATA", content_type="image/png"
            ),
        },
        format="multipart",
    )
    assert response.status_code == 201, response.content
    body = response.json()
    assert body["has_attachment"] is True
    assert "attachment_key" not in body
    payment = PaymentRecord.objects.get(pk=body["id"])
    assert payment.attachment_key.startswith(f"payments/{order_number}/")
    assert payment.attachment_key.endswith("_check.png")
    assert len(uploaded) == 1
    key, content, content_type = uploaded[0]
    assert key == payment.attachment_key
    assert content == b"PNGDATA"
    assert content_type == "image/png"

    receipt_url = f"/api/v1/payments/{payment.id}/receipt-url/"
    owner_response = customer_client.get(receipt_url)
    assert owner_response.status_code == 200
    receipt = owner_response.json()
    assert receipt["payment_id"] == str(payment.id)
    assert receipt["expires_in"] == 900
    assert "X-Amz-Signature=" in receipt["url"]
    assert "X-Amz-Expires=900" in receipt["url"]
    assert "honar-beton-private-test" in receipt["url"]
    assert payment.attachment_key in receipt["url"]

    assert APIClient().get(receipt_url).status_code == 401
    assert other_client.get(receipt_url).status_code == 404
    assert client_for(content_manager).get(receipt_url).status_code == 404
    assert client_for(order_operator).get(receipt_url).status_code == 200
    assert admin_client.get(receipt_url).status_code == 200

    no_attachment_url = f"/api/v1/payments/{deposit['payment_id']}/receipt-url/"
    assert customer_client.get(no_attachment_url).status_code == 404
    assert (
        customer_client.get(
            "/api/v1/payments/00000000-0000-0000-0000-000000000000/receipt-url/"
        ).status_code
        == 404
    )

    count_before = PaymentRecord.objects.count()
    with override_settings(PAYMENT_ATTACHMENT_MAX_SIZE=3):
        oversize = admin_client.post(
            manual_url(order_number),
            {
                "payment_type": "MANUAL_CHECK",
                "amount": 10000,
                "check_due_date": due_date,
                "attachment": SimpleUploadedFile(
                    "big.png", b"TOO-LARGE", content_type="image/png"
                ),
            },
            format="multipart",
        )
    assert oversize.status_code == 400
    assert oversize.json()["error"]["code"] == "VALIDATION_ERROR"
    assert PaymentRecord.objects.count() == count_before
    assert len(uploaded) == 1

    def failing_upload(file_key, content, content_type="application/octet-stream"):
        raise RuntimeError("s3 down")

    monkeypatch.setattr("apps.core.storage.upload_private_file", failing_upload)
    failed = admin_client.post(
        manual_url(order_number),
        {
            "payment_type": "MANUAL_CHECK",
            "amount": 10000,
            "check_due_date": due_date,
            "attachment": SimpleUploadedFile(
                "fail.png", b"DATA", content_type="image/png"
            ),
        },
        format="multipart",
    )
    assert failed.status_code == 502
    assert failed.json()["error"]["code"] == "STORAGE_UNAVAILABLE"
    assert PaymentRecord.objects.count() == count_before


def test_upload_private_file_helper_uses_private_bucket(monkeypatch):
    from apps.core import storage

    calls = []

    class FakeClient:
        def put_object(self, **kwargs):
            calls.append(kwargs)

    monkeypatch.setattr(storage, "_client", lambda: FakeClient())
    key = storage.upload_private_file(
        "/receipts/check-1.pdf", "hello", content_type="application/pdf"
    )
    assert key == "receipts/check-1.pdf"
    assert calls == [
        {
            "Bucket": "honar-beton-private-test",
            "Key": "receipts/check-1.pdf",
            "Body": b"hello",
            "ContentType": "application/pdf",
        }
    ]
    for bad_key in ("", "   ", None, "/"):
        with pytest.raises(ValueError):
            storage.upload_private_file(bad_key, b"x")
