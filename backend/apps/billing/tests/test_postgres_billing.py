import threading

import pytest
from django.db import connection, connections
from django.test.utils import CaptureQueriesContext

from apps.accounts.models import User
from apps.billing import services as billing_services
from apps.billing.models import PaymentRecord
from apps.notifications.models import Notification
from apps.orders.models import Order
from apps.orders.tests.helpers import make_variant

from .helpers import accept_contract, deposit_paid_order, make_order, pay_deposit

pytestmark = pytest.mark.django_db


@pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="select_for_update is a no-op on SQLite",
)
def test_contract_acceptance_and_deposit_initiation_issue_row_locks(
    customer_client, admin_client, category
):
    variant = make_variant(category, sku="PG-BILL-LOCK", fixed_price=100000)
    order = make_order(customer_client, variant, 2)
    order_number = order["order_number"]
    with CaptureQueriesContext(connection) as context:
        accepted = accept_contract(customer_client, order_number)
    assert accepted.status_code == 201
    sql = "\n".join(query["sql"].lower() for query in context.captured_queries)
    assert "for update" in sql
    assert "orders_order" in sql

    with CaptureQueriesContext(connection) as context:
        initiated = pay_deposit(customer_client, order_number)
    assert initiated.status_code == 201
    sql = "\n".join(query["sql"].lower() for query in context.captured_queries)
    assert "for update" in sql
    assert "orders_order" in sql
    assert "billing_paymentrecord" in sql


@pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="select_for_update is a no-op on SQLite",
)
def test_manual_payment_status_update_issues_row_locks(
    customer_client, admin_client, category
):
    variant = make_variant(category, sku="PG-BILL-MAN", fixed_price=100000)
    order_number, _ = deposit_paid_order(customer_client, variant, 2)
    created = admin_client.post(
        f"/api/v1/admin/orders/{order_number}/payments/manual/",
        {
            "payment_type": "MANUAL_CHECK",
            "amount": 50000,
            "check_due_date": "2026-12-30",
        },
        format="json",
    )
    assert created.status_code == 201
    with CaptureQueriesContext(connection) as context:
        updated = admin_client.patch(
            f"/api/v1/admin/payments/{created.json()['id']}/status/",
            {"status": "CLEARED"},
            format="json",
        )
    assert updated.status_code == 200
    sql = "\n".join(query["sql"].lower() for query in context.captured_queries)
    assert "for update" in sql
    assert "orders_order" in sql
    assert "billing_paymentrecord" in sql


@pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="Real row locking requires PostgreSQL",
)
@pytest.mark.django_db(transaction=True)
def test_concurrent_gateway_callback_credits_deposit_exactly_once(
    customer, customer_client, category
):
    variant = make_variant(category, sku="PG-BILL-CB", fixed_price=100000)
    order = make_order(customer_client, variant, 2)
    order_number = order["order_number"]
    assert accept_contract(customer_client, order_number).status_code == 201
    initiated = pay_deposit(customer_client, order_number)
    assert initiated.status_code == 201
    authority = initiated.json()["authority"]

    barrier = threading.Barrier(2)
    results = []
    errors = []
    guarded = threading.Lock()

    def worker():
        connections.close_all()
        try:
            barrier.wait(timeout=10)
            result = billing_services.handle_gateway_callback(
                authority=authority, status="OK"
            )
            with guarded:
                results.append(result)
        except Exception as exc:  # pragma: no cover - failure path
            with guarded:
                errors.append(exc)
        finally:
            connections.close_all()

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)

    assert errors == []
    assert len(results) == 2
    assert all(result["success"] is True for result in results)
    assert sorted(result["already_processed"] for result in results) == [False, True]
    order_row = Order.objects.get(order_number=order_number)
    assert order_row.status == Order.Status.DEPOSIT_PAID_IN_PROGRESS
    assert order_row.paid_amount == 10000
    assert order_row.remaining_balance == 190000
    assert (
        PaymentRecord.objects.filter(
            order=order_row, status=PaymentRecord.Status.VERIFIED
        ).count()
        == 1
    )
    assert Notification.objects.filter(
        user_id=customer.id, title="پرداخت بیعانه تأیید شد"
    ).count() == 1
