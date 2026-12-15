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
