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


def test_openapi_schema_documents_phase_five_specialists_and_cms_endpoints():
    response = APIClient().get(
        "/api/schema/",
        HTTP_ACCEPT="application/vnd.oai.openapi+json",
    )
    assert response.status_code == 200
    paths = response.json()["paths"]
    for path in [
        "/api/v1/specialists/categories/",
        "/api/v1/specialists/",
        "/api/v1/specialists/{slug}/",
        "/api/v1/specialists/requests/",
        "/api/v1/specialists/requests/upload-attachment/",
        "/api/v1/specialists/requests/{request_id}/",
        "/api/v1/specialists/requests/{request_id}/decide/",
        "/api/v1/admin/specialists/",
        "/api/v1/admin/specialists/{id}/",
        "/api/v1/admin/specialists/categories/",
        "/api/v1/admin/specialists/categories/{id}/",
        "/api/v1/admin/specialists/{specialist_id}/portfolio/",
        "/api/v1/admin/specialists/{specialist_id}/portfolio/{id}/",
        "/api/v1/admin/specialists/requests/",
        "/api/v1/admin/specialists/requests/{id}/",
        "/api/v1/admin/specialists/requests/{request_id}/proposal/",
        "/api/v1/admin/specialists/requests/{request_id}/status/",
        "/api/v1/admin/system-settings/",
        "/api/v1/team/portfolio/",
        "/api/v1/team/portfolio/{slug}/",
        "/api/v1/team/services/",
        "/api/v1/team/services/{slug}/",
        "/api/v1/team/leads/",
        "/api/v1/admin/cms/portfolio/",
        "/api/v1/admin/cms/portfolio/{id}/",
        "/api/v1/admin/cms/services/",
        "/api/v1/admin/cms/services/{id}/",
        "/api/v1/admin/cms/leads/",
        "/api/v1/admin/cms/leads/{id}/",
    ]:
        assert path in paths, path


def _resolve_schema(schema, node):
    while isinstance(node, dict) and "$ref" in node:
        name = node["$ref"].split("/")[-1]
        node = schema["components"]["schemas"][name]
    return node


def test_openapi_documents_phase_five_headers_pagination_and_shipping_address():
    response = APIClient().get(
        "/api/schema/",
        HTTP_ACCEPT="application/vnd.oai.openapi+json",
    )
    assert response.status_code == 200
    schema = response.json()
    paths = schema["paths"]

    for path in [
        "/api/v1/quotes/",
        "/api/v1/orders/",
        "/api/v1/orders/{order_number}/pay-deposit/",
        "/api/v1/orders/{order_number}/accept-contract/",
    ]:
        parameters = paths[path]["post"].get("parameters", [])
        header = next(
            (
                parameter
                for parameter in parameters
                if parameter.get("name") == "Idempotency-Key"
                and parameter.get("in") == "header"
            ),
            None,
        )
        assert header is not None, path
        assert header["required"] is True, path

    for path in ["/api/v1/catalog/products/", "/api/v1/specialists/"]:
        content = paths[path]["get"]["responses"]["200"]["content"][
            "application/json"
        ]
        response_schema = _resolve_schema(schema, content["schema"])
        assert {
            "count",
            "next",
            "previous",
            "results",
        } <= set(response_schema.get("properties", {})), path

    order_request = _resolve_schema(
        schema,
        paths["/api/v1/orders/"]["post"]["requestBody"]["content"][
            "application/json"
        ]["schema"],
    )
    address_schema = _resolve_schema(
        schema, order_request["properties"]["shipping_address"]
    )
    if "oneOf" in address_schema:
        address_schema = next(
            _resolve_schema(schema, branch)
            for branch in address_schema["oneOf"]
            if not (branch.get("type") == "null" and "$ref" not in branch)
        )
    assert {
        "Province",
        "City",
        "Street",
        "PostalCode",
        "Coordinates",
        "ReceiverName",
        "ReceiverPhone",
    } <= set(address_schema.get("properties", {}))

    lead_schema = _resolve_schema(
        schema, {"$ref": "#/components/schemas/TeamServiceLead"}
    )
    assert "tracking_code" in lead_schema.get("properties", {})
