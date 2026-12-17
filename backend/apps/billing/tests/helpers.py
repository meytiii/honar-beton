import uuid

from rest_framework.test import APIClient

from apps.orders.tests.helpers import add_cart_item, post_order


def key(prefix="k"):
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


def make_order(
    client,
    variant,
    quantity,
    *,
    shipping_method="CUSTOMER_PICKUP",
    shipping_address=None,
):
    added = add_cart_item(client, variant, quantity)
    assert added.status_code == 201, added.content
    response = post_order(
        client,
        key=key("order"),
        shipping_method=shipping_method,
        shipping_address=shipping_address,
    )
    assert response.status_code == 201, response.content
    return response.json()


def accept_contract(client, order_number, idem_key=None, **extra):
    return client.post(
        f"/api/v1/orders/{order_number}/accept-contract/",
        format="json",
        HTTP_IDEMPOTENCY_KEY=idem_key or key("accept"),
        **extra,
    )


def pay_deposit(client, order_number, idem_key=None):
    return client.post(
        f"/api/v1/orders/{order_number}/pay-deposit/",
        format="json",
        HTTP_IDEMPOTENCY_KEY=idem_key or key("deposit"),
    )


def gateway_callback(authority, status="OK", method="get"):
    client = APIClient()
    if method == "post":
        return client.post(
            "/api/v1/payments/gateway/callback/",
            {"Authority": authority, "Status": status},
            format="json",
        )
    return client.get(
        "/api/v1/payments/gateway/callback/",
        {"Authority": authority, "Status": status},
    )


def deposit_paid_order(
    client,
    variant,
    quantity=2,
    *,
    shipping_method="CUSTOMER_PICKUP",
    shipping_address=None,
):
    order = make_order(
        client,
        variant,
        quantity,
        shipping_method=shipping_method,
        shipping_address=shipping_address,
    )
    order_number = order["order_number"]
    accepted = accept_contract(client, order_number)
    assert accepted.status_code == 201, accepted.content
    initiated = pay_deposit(client, order_number)
    assert initiated.status_code == 201, initiated.content
    authority = initiated.json()["authority"]
    callback = gateway_callback(authority)
    assert callback.status_code == 200, callback.content
    assert callback.json()["success"] is True
    return order_number, initiated.json()
