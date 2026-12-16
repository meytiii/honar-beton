from rest_framework.test import APIClient


def test_openapi_schema_is_31_and_documents_phase_one_endpoints():
    response = APIClient().get(
        "/api/schema/",
        HTTP_ACCEPT="application/vnd.oai.openapi+json",
    )
    assert response.status_code == 200
    schema = response.json()
    assert schema["openapi"].startswith("3.1")
    assert "/api/v1/auth/otp/request/" in schema["paths"]
    assert "/api/v1/auth/otp/verify/" in schema["paths"]
    assert "/api/v1/auth/token/refresh/" in schema["paths"]
    assert "/api/v1/me/" in schema["paths"]
    assert "/api/v1/admin/roles/" in schema["paths"]
    assert "/api/v1/admin/staff/" in schema["paths"]
    assert "/api/v1/admin/audit-logs/" in schema["paths"]
    assert "/api/v1/catalog/categories/" in schema["paths"]
    assert "/api/v1/catalog/categories/{slug}/filters/" in schema["paths"]
    assert "/api/v1/catalog/products/" in schema["paths"]
    assert "/api/v1/catalog/products/{slug}/" in schema["paths"]
    assert "/api/v1/admin/catalog/categories/" in schema["paths"]
    assert "/api/v1/admin/catalog/categories/{category_id}/attributes/" in schema["paths"]
    assert "/api/v1/admin/catalog/categories/{category_id}/import-template/" in schema["paths"]
    assert "/api/v1/admin/catalog/categories/{category_id}/import-preview/" in schema["paths"]
    assert "/api/v1/admin/catalog/categories/{category_id}/export/" in schema["paths"]
    assert "/api/v1/admin/catalog/products/{product_id}/variants/" in schema["paths"]
    assert "/api/v1/admin/catalog/import-jobs/{job_id}/commit/" in schema["paths"]


def test_openapi_schema_documents_phase_three_endpoints():
    response = APIClient().get(
        "/api/schema/",
        HTTP_ACCEPT="application/vnd.oai.openapi+json",
    )
    assert response.status_code == 200
    schema = response.json()
    paths = schema["paths"]
    for path in [
        "/api/v1/quotes/",
        "/api/v1/quotes/{quote_id}/",
        "/api/v1/quotes/{quote_id}/items/{item_id}/decide/",
        "/api/v1/cart/",
        "/api/v1/cart/items/",
        "/api/v1/cart/items/{item_id}/",
        "/api/v1/orders/",
        "/api/v1/orders/{order_number}/",
        "/api/v1/orders/{order_number}/items/{item_id}/remove-expired/",
        "/api/v1/admin/quotes/",
        "/api/v1/admin/quotes/{id}/",
        "/api/v1/admin/quotes/{quote_id}/items/{item_id}/",
        "/api/v1/admin/orders/",
        "/api/v1/admin/orders/{order_number}/",
        "/api/v1/admin/orders/{order_number}/set-shipping/",
        "/api/v1/admin/orders/{order_number}/status/",
        "/api/v1/admin/orders/{order_number}/revise-items/",
        "/api/v1/me/notifications/",
        "/api/v1/me/notifications/mark-read/",
    ]:
        assert path in paths, path


def test_openapi_schema_documents_phase_four_billing_endpoints():
    response = APIClient().get(
        "/api/schema/",
        HTTP_ACCEPT="application/vnd.oai.openapi+json",
    )
    assert response.status_code == 200
    paths = response.json()["paths"]
    for path in [
        "/api/v1/orders/{order_number}/contract-preview/",
        "/api/v1/orders/{order_number}/accept-contract/",
        "/api/v1/orders/{order_number}/contract/",
        "/api/v1/orders/{order_number}/pay-deposit/",
        "/api/v1/orders/{order_number}/payments/",
        "/api/v1/payments/gateway/callback/",
        "/api/v1/payments/{payment_id}/receipt-url/",
        "/api/v1/admin/orders/{order_number}/payments/manual/",
        "/api/v1/admin/payments/{payment_id}/status/",
        "/api/v1/admin/billing/overview/",
    ]:
        assert path in paths, path
