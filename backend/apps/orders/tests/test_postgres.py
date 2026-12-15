import threading

import pytest
from django.db import connection, connections
from django.test.utils import CaptureQueriesContext

from apps.accounts.models import User
from apps.catalog.tests.helpers import client_for
from apps.core.exceptions import ValidationError
from apps.orders import services as order_services
from apps.orders.models import Order

from .helpers import add_cart_item, make_quoted_item, make_variant, post_order

from apps.orders.tests.conftest import (  # noqa: F401 - fixture re-exports
    admin_client,
    category,
    customer,
    customer_client,
    order_operator,
    other_client,
    other_customer,
    sales_manager,
)

pytestmark = pytest.mark.django_db


@pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="select_for_update is a no-op on SQLite",
)
def test_order_creation_issues_select_for_update_on_postgres(customer_client, category):
    fixed = make_variant(category, sku="PG-ORDER-LOCK", fixed_price=100000)
    assert add_cart_item(customer_client, fixed, 2).status_code == 201
    with CaptureQueriesContext(connection) as context:
        response = post_order(customer_client, key="pg-order-lock")
    assert response.status_code == 201
    sql = "\n".join(query["sql"].lower() for query in context.captured_queries)
    assert "for update" in sql
    assert "orders_cart" in sql
    assert "orders_cartitem" in sql
    assert "catalog_productvariant" in sql
    assert Order.objects.count() == 1


@pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="select_for_update is a no-op on SQLite",
)
def test_quote_acceptance_issues_select_for_update_on_postgres(
    customer, customer_client, sales_manager, admin_client, category, sms_provider
):
    variant = make_variant(category, sku="PG-QUOTE-LOCK", pricing_type="QUOTE")
    quote, item = make_quoted_item(
        sales_manager, customer, variant, quantity="1"
    )
    with CaptureQueriesContext(connection) as context:
        response = customer_client.post(
            f"/api/v1/quotes/{quote.id}/items/{item.id}/decide/",
            {"decision": "ACCEPT"},
            format="json",
        )
    assert response.status_code == 200
    sql = "\n".join(query["sql"].lower() for query in context.captured_queries)
    assert "for update" in sql
    assert "quotes_quoterequestitem" in sql
    assert "quotes_quoterequest" in sql
    assert "orders_cart" in sql


@pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="Real row locking requires PostgreSQL",
)
@pytest.mark.django_db(transaction=True)
def test_concurrent_order_creation_from_same_cart_creates_one_order(
    customer, customer_client, category
):
    fixed = make_variant(category, sku="PG-CONCURRENT", fixed_price=100000)
    assert add_cart_item(customer_client, fixed, 2).status_code == 201
    user_id = customer.id
    barrier = threading.Barrier(2)
    created = []
    failures = []
    guarded = threading.Lock()

    def worker():
        connections.close_all()
        try:
            barrier.wait(timeout=10)
            user = User.objects.get(pk=user_id)
            order = order_services.create_order(
                user=user, shipping_method="CUSTOMER_PICKUP"
            )
            with guarded:
                created.append(order.order_number)
        except Exception as exc:  # pragma: no cover - failure path
            with guarded:
                failures.append(exc)
        finally:
            connections.close_all()

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)

    assert len(created) == 1, failures
    assert len(failures) == 1
    assert isinstance(failures[0], ValidationError)
    assert Order.objects.count() == 1
    assert Order.objects.get().items.count() == 1
