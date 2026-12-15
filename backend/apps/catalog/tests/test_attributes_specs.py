import pytest

from apps.accounts.models import AuditLog
from apps.catalog.models import CategoryAttribute, Product

from .helpers import client_for, make_category, make_staff

pytestmark = pytest.mark.django_db

PRODUCT_URL = "/api/v1/admin/catalog/products/"


@pytest.fixture
def admin_client():
    return client_for(make_staff("ContentManager", "09130000010"))


@pytest.fixture
def schema_category(admin_client):
    parent = make_category("والد", "parent")
    child = make_category("فرزند", "child", parent=parent)
    parent_url = f"/api/v1/admin/catalog/categories/{parent.id}/attributes/"
    child_url = f"/api/v1/admin/catalog/categories/{child.id}/attributes/"

    responses = [
        admin_client.post(
            parent_url,
            {
                "name": "برند",
                "code": "brand",
                "data_type": "TEXT",
                "is_required": True,
            },
            format="json",
        ),
        admin_client.post(
            parent_url,
            {
                "name": "مقاومت فشاری",
                "code": "strength",
                "data_type": "INTEGER",
                "unit_label": "kg/cm2",
            },
            format="json",
        ),
        admin_client.post(
            child_url,
            {
                "name": "پرداخت سطح",
                "code": "finish",
                "data_type": "SELECT",
                "options": ["کروم", "طلایی"],
                "is_required": True,
            },
            format="json",
        ),
        admin_client.post(
            child_url,
            {
                "name": "ضخامت",
                "code": "thickness",
                "data_type": "DECIMAL",
                "unit_label": "cm",
            },
            format="json",
        ),
        admin_client.post(
            child_url,
            {
                "name": "ضدآب",
                "code": "waterproof",
                "data_type": "BOOLEAN",
            },
            format="json",
        ),
    ]
    assert [response.status_code for response in responses] == [201] * 5
    return parent, child


def test_attribute_crud_validation_and_audit(admin_client, schema_category):
    parent, _ = schema_category
    list_url = f"/api/v1/admin/catalog/categories/{parent.id}/attributes/"
    response = admin_client.get(list_url)
    assert response.status_code == 200
    assert {item["code"] for item in response.json()} == {"brand", "strength"}

    duplicate = admin_client.post(
        list_url,
        {"name": "تکراری", "code": "brand", "data_type": "TEXT"},
        format="json",
    )
    assert duplicate.status_code == 400
    assert duplicate.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "code" in duplicate.json()["error"]["details"]

    invalid_code = admin_client.post(
        list_url,
        {"name": "نامعتبر", "code": "Bad Code", "data_type": "TEXT"},
        format="json",
    )
    assert invalid_code.status_code == 400
    assert "code" in invalid_code.json()["error"]["details"]

    reserved_code = admin_client.post(
        list_url,
        {"name": "رزرو", "code": "contains", "data_type": "TEXT"},
        format="json",
    )
    assert reserved_code.status_code == 400

    select_without_options = admin_client.post(
        list_url,
        {"name": "انتخابی", "code": "choice", "data_type": "SELECT"},
        format="json",
    )
    assert select_without_options.status_code == 400
    assert "options" in select_without_options.json()["error"]["details"]

    text_with_options = admin_client.post(
        list_url,
        {
            "name": "متنی",
            "code": "note",
            "data_type": "TEXT",
            "options": ["a"],
        },
        format="json",
    )
    assert text_with_options.status_code == 400

    attribute = CategoryAttribute.objects.get(category=parent, code="brand")
    detail_url = f"{list_url}{attribute.id}/"
    code_change = admin_client.patch(
        detail_url,
        {"code": "new_brand"},
        format="json",
    )
    assert code_change.status_code == 400

    updated = admin_client.patch(
        detail_url,
        {"name": "برند اصلی", "is_filterable": False},
        format="json",
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "برند اصلی"
    assert updated.json()["is_filterable"] is False

    log = AuditLog.objects.filter(action="category_attribute.update").latest("created_at")
    assert log.entity_id == attribute.id
    assert log.changes["before"]["name"] == "برند"
    assert log.changes["after"]["name"] == "برند اصلی"
    assert log.changes["after"]["is_filterable"] is False


def test_product_specs_validated_against_inherited_schema(admin_client, schema_category):
    _, child = schema_category

    missing = admin_client.post(
        PRODUCT_URL,
        {
            "category": str(child.id),
            "name": "محصول ناقص",
            "slug": "missing-specs",
            "specifications": {},
        },
        format="json",
    )
    assert missing.status_code == 400
    assert missing.json()["error"]["code"] == "VALIDATION_ERROR"
    spec_errors = missing.json()["error"]["details"]["specifications"]
    assert "brand" in spec_errors
    assert "finish" in spec_errors
    assert "strength" not in spec_errors

    invalid = admin_client.post(
        PRODUCT_URL,
        {
            "category": str(child.id),
            "name": "محصول نامعتبر",
            "slug": "invalid-specs",
            "specifications": {
                "brand": "ABC",
                "strength": "not-a-number",
                "finish": "مس",
                "thickness": "ضخیم",
                "waterproof": "maybe",
                "unknown_attr": "x",
            },
        },
        format="json",
    )
    assert invalid.status_code == 400
    errors = invalid.json()["error"]["details"]["specifications"]
    assert set(errors) == {
        "strength",
        "finish",
        "thickness",
        "waterproof",
        "unknown_attr",
    }
    assert "finish" in errors and "گزینه" in errors["finish"][0]

    valid = admin_client.post(
        PRODUCT_URL,
        {
            "category": str(child.id),
            "name": "محصول کامل",
            "slug": "valid-product",
            "specifications": {
                "brand": "ABC",
                "strength": "30",
                "finish": "کروم",
                "thickness": "12.5",
                "waterproof": "true",
            },
        },
        format="json",
    )
    assert valid.status_code == 201
    product = Product.objects.get(pk=valid.json()["id"])
    assert product.specifications == {
        "brand": "ABC",
        "strength": 30,
        "finish": "کروم",
        "thickness": 12.5,
        "waterproof": True,
    }

    update_invalid = admin_client.patch(
        f"{PRODUCT_URL}{product.id}/",
        {"specifications": {"brand": "ABC", "finish": "کروم", "strength": 1.5}},
        format="json",
    )
    assert update_invalid.status_code == 400
    assert "strength" in update_invalid.json()["error"]["details"]["specifications"]


def test_product_on_parent_category_only_requires_ancestor_attributes(
    admin_client, schema_category
):
    parent, _ = schema_category
    response = admin_client.post(
        PRODUCT_URL,
        {
            "category": str(parent.id),
            "name": "محصول والد",
            "specifications": {"brand": "XY", "strength": 25},
        },
        format="json",
    )
    assert response.status_code == 201
    assert response.json()["specifications"] == {"brand": "XY", "strength": 25}


def test_changing_product_category_revalidates_specs(admin_client, schema_category):
    parent, child = schema_category
    created = admin_client.post(
        PRODUCT_URL,
        {
            "category": str(parent.id),
            "name": "قابل انتقال",
            "specifications": {"brand": "XY"},
        },
        format="json",
    )
    assert created.status_code == 201
    product_id = created.json()["id"]

    rejected = admin_client.patch(
        f"{PRODUCT_URL}{product_id}/",
        {"category": str(child.id)},
        format="json",
    )
    assert rejected.status_code == 400
    assert "finish" in rejected.json()["error"]["details"]["specifications"]

    accepted = admin_client.patch(
        f"{PRODUCT_URL}{product_id}/",
        {
            "category": str(child.id),
            "specifications": {"brand": "XY", "finish": "طلایی"},
        },
        format="json",
    )
    assert accepted.status_code == 200
    assert accepted.json()["specifications"] == {"brand": "XY", "finish": "طلایی"}


def test_deleting_attribute_removes_stale_specs_from_products(admin_client, schema_category):
    parent, _ = schema_category
    created = admin_client.post(
        PRODUCT_URL,
        {
            "category": str(parent.id),
            "name": "محصول با ویژگی",
            "specifications": {"brand": "XY", "strength": 30},
        },
        format="json",
    )
    assert created.status_code == 201
    product = Product.objects.get(pk=created.json()["id"])
    attribute = CategoryAttribute.objects.get(category=parent, code="strength")
    url = f"/api/v1/admin/catalog/categories/{parent.id}/attributes/{attribute.id}/"
    deleted = admin_client.delete(url)
    assert deleted.status_code == 204
    product.refresh_from_db()
    assert product.specifications == {"brand": "XY"}
    log = AuditLog.objects.filter(action="category_attribute.delete").latest("created_at")
    assert log.entity_id == attribute.id
    assert log.changes["after"] == {}
