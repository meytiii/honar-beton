import uuid

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import AuditLog
from apps.catalog.models import (
    Category,
    CategoryAttribute,
    ImportJob,
    ProductMedia,
    ProductVariant,
)

from .helpers import client_for, make_category, make_customer, make_product, make_staff

pytestmark = pytest.mark.django_db

CATEGORIES_URL = "/api/v1/admin/catalog/categories/"
PRODUCTS_URL = "/api/v1/admin/catalog/products/"
IMPORT_JOBS_URL = "/api/v1/admin/catalog/import-jobs/"


def _template_url(category):
    return f"{CATEGORIES_URL}{category.id}/import-template/"


def _export_url(category):
    return f"{CATEGORIES_URL}{category.id}/export/"


def _preview_url(category):
    return f"{CATEGORIES_URL}{category.id}/import-preview/"


def test_admin_catalog_rbac_matrix():
    category = make_category("دسته", "cat")
    product = make_product(category, "محصول", "prod")
    variant = product.variants.get()
    job = ImportJob.objects.create(
        uploaded_by=make_customer("09130000199"),
        category=category,
        file_key="x.csv",
    )
    attributes_url = f"{CATEGORIES_URL}{category.id}/attributes/"
    variants_url = f"{PRODUCTS_URL}{product.id}/variants/"
    commit_url = f"{IMPORT_JOBS_URL}{job.id}/commit/"

    content = client_for(make_staff("ContentManager", "09130000101"))
    sales = client_for(make_staff("SalesManager", "09130000102"))
    operator = client_for(make_staff("OrderOperator", "09130000103"))
    customer = client_for(make_customer("09130000104"))
    anonymous = APIClient()

    protected_gets = [
        CATEGORIES_URL,
        PRODUCTS_URL,
        attributes_url,
        variants_url,
        _template_url(category),
        _export_url(category),
        IMPORT_JOBS_URL,
    ]
    assert anonymous.get(CATEGORIES_URL).status_code == 401
    assert anonymous.post(CATEGORIES_URL, {"name": "x"}, format="json").status_code == 401

    for url in protected_gets:
        customer_resp = customer.get(url)
        assert customer_resp.status_code == 403
        assert customer_resp.json()["error"]["code"] == "PERMISSION_DENIED"
        operator_resp = operator.get(url)
        assert operator_resp.status_code == 403
        for allowed in (content, sales):
            assert allowed.get(url).status_code == 200

    for url, method in (
        (CATEGORIES_URL, "post"),
        (attributes_url, "post"),
        (PRODUCTS_URL, "post"),
        (variants_url, "post"),
        (_preview_url(category), "post"),
        (commit_url, "post"),
    ):
        response = getattr(operator, method)(url, {}, format="json")
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "PERMISSION_DENIED"

    created_by_content = content.post(
        CATEGORIES_URL, {"name": "دسته مدیر محتوا"}, format="json"
    )
    assert created_by_content.status_code == 201
    created_by_sales = sales.post(
        CATEGORIES_URL, {"name": "دسته مدیر فروش"}, format="json"
    )
    assert created_by_sales.status_code == 201


def test_admin_crud_writes_audit_logs_with_before_after_and_ip():
    admin = make_staff("ContentManager", "09130000110")
    client = client_for(admin)
    parent = make_category("ریشه", "root")
    CategoryAttribute.objects.create(
        category=parent,
        name="برند",
        code="brand",
        data_type="TEXT",
        is_required=True,
    )

    created = client.post(
        CATEGORIES_URL,
        {"name": "دسته جدید", "slug": "new-cat"},
        format="json",
    )
    assert created.status_code == 201
    category_id = created.json()["id"]
    create_log = AuditLog.objects.filter(
        action="category.create", entity_id=category_id
    ).get()
    assert create_log.actor == admin
    assert create_log.entity_type == "Category"
    assert create_log.changes["before"] == {}
    assert create_log.changes["after"]["name"] == "دسته جدید"
    assert create_log.changes["after"]["slug"] == "new-cat"
    assert create_log.ip_address == "127.0.0.1"

    renamed = client.patch(
        f"{CATEGORIES_URL}{category_id}/",
        {"name": "دسته تغییر یافته"},
        format="json",
    )
    assert renamed.status_code == 200
    update_log = AuditLog.objects.filter(
        action="category.update", entity_id=category_id
    ).get()
    assert update_log.changes["before"]["name"] == "دسته جدید"
    assert update_log.changes["after"]["name"] == "دسته تغییر یافته"

    attribute = client.post(
        f"{CATEGORIES_URL}{category_id}/attributes/",
        {"name": "ضخامت", "code": "thickness", "data_type": "TEXT"},
        format="json",
    )
    assert attribute.status_code == 201
    attr_id = attribute.json()["id"]
    attr_log = AuditLog.objects.filter(
        action="category_attribute.create", entity_id=attr_id
    ).get()
    assert attr_log.changes["after"]["code"] == "thickness"

    product = client.post(
        PRODUCTS_URL,
        {
            "category": category_id,
            "name": "محصول",
            "slug": "audited-product",
            "media": [{"file_key": "main.jpg", "is_primary": True}],
        },
        format="json",
    )
    assert product.status_code == 201
    product_id = product.json()["id"]
    product_log = AuditLog.objects.filter(
        action="product.create", entity_id=product_id
    ).get()
    assert product_log.changes["after"]["slug"] == "audited-product"
    assert product_log.changes["after"]["media"][0]["file_key"] == "main.jpg"
    assert len(product_log.changes["after"]["variants"]) == 1

    updated = client.patch(
        f"{PRODUCTS_URL}{product_id}/",
        {"name": "محصول ویرایش‌شده", "description": "توضیح"},
        format="json",
    )
    assert updated.status_code == 200
    product_update_log = AuditLog.objects.filter(
        action="product.update", entity_id=product_id
    ).get()
    assert product_update_log.changes["before"]["name"] == "محصول"
    assert product_update_log.changes["after"]["name"] == "محصول ویرایش‌شده"

    variant = client.post(
        f"{PRODUCTS_URL}{product_id}/variants/",
        {
            "sku": "AUDIT-SKU",
            "pricing_type": "FIXED",
            "fixed_price": 150000,
            "sales_unit": "عدد",
        },
        format="json",
    )
    assert variant.status_code == 201
    variant_id = variant.json()["id"]
    variant_log = AuditLog.objects.filter(
        action="product_variant.create", entity_id=variant_id
    ).get()
    assert variant_log.changes["after"]["sku"] == "AUDIT-SKU"

    variant_patch = client.patch(
        f"{PRODUCTS_URL}{product_id}/variants/{variant_id}/",
        {"fixed_price": 175000},
        format="json",
    )
    assert variant_patch.status_code == 200
    variant_update_log = AuditLog.objects.filter(
        action="product_variant.update", entity_id=variant_id
    ).get()
    assert variant_update_log.changes["before"]["fixed_price"] == 150000
    assert variant_update_log.changes["after"]["fixed_price"] == 175000

    deleted = client.delete(f"{PRODUCTS_URL}{product_id}/variants/{variant_id}/")
    assert deleted.status_code == 204
    assert AuditLog.objects.filter(
        action="product_variant.delete", entity_id=variant_id
    ).exists()

    deleted_product = client.delete(f"{PRODUCTS_URL}{product_id}/")
    assert deleted_product.status_code == 204
    product_delete_log = AuditLog.objects.filter(
        action="product.delete", entity_id=product_id
    ).get()
    assert product_delete_log.changes["after"] == {}

    deleted_attr = client.delete(
        f"{CATEGORIES_URL}{category_id}/attributes/{attr_id}/"
    )
    assert deleted_attr.status_code == 204

    deleted_category = client.delete(f"{CATEGORIES_URL}{category_id}/")
    assert deleted_category.status_code == 204
    category_delete_log = AuditLog.objects.filter(
        action="category.delete", entity_id=category_id
    ).get()
    assert category_delete_log.changes["before"]["slug"] == "new-cat"
    assert category_delete_log.changes["after"] == {}


def test_product_media_validation_and_replacement():
    client = client_for(make_staff("ContentManager", "09130000111"))
    category = make_category("دسته", "media-cat")

    too_many_primary = client.post(
        PRODUCTS_URL,
        {
            "category": str(category.id),
            "name": "محصول",
            "media": [
                {"file_key": "a.jpg", "is_primary": True},
                {"file_key": "b.jpg", "is_primary": True},
            ],
        },
        format="json",
    )
    assert too_many_primary.status_code == 400
    assert too_many_primary.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "media" in too_many_primary.json()["error"]["details"]

    created = client.post(
        PRODUCTS_URL,
        {
            "category": str(category.id),
            "name": "محصول رسانه‌دار",
            "media": [
                {"file_key": "b.jpg", "sort_order": 2},
                {"file_key": "a.jpg", "is_primary": True, "sort_order": 1},
            ],
        },
        format="json",
    )
    assert created.status_code == 201
    product_id = created.json()["id"]
    media = created.json()["media"]
    assert [item["file_key"] for item in media] == ["a.jpg", "b.jpg"]
    assert media[0]["is_primary"] is True

    replaced = client.patch(
        f"{PRODUCTS_URL}{product_id}/",
        {"media": [{"file_key": "c.jpg", "is_primary": True}]},
        format="json",
    )
    assert replaced.status_code == 200
    assert [item["file_key"] for item in replaced.json()["media"]] == ["c.jpg"]
    assert ProductMedia.objects.filter(product_id=product_id).count() == 1

    without_media = client.patch(
        f"{PRODUCTS_URL}{product_id}/",
        {"name": "نام تازه"},
        format="json",
    )
    assert without_media.status_code == 200
    assert [item["file_key"] for item in without_media.json()["media"]] == ["c.jpg"]
    assert without_media.json()["variants"][0]["is_default"] is True


def test_admin_error_envelopes_and_duplicate_validations():
    client = client_for(make_staff("ContentManager", "09130000112"))
    category = make_category("دسته", "err-cat")
    product = make_product(category, "محصول", "err-product")
    variant = product.variants.get()

    missing = client.get(f"{PRODUCTS_URL}{uuid.uuid4()}/")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "NOT_FOUND"

    missing_category_product = client.post(
        PRODUCTS_URL,
        {"category": str(uuid.uuid4()), "name": "محصول"},
        format="json",
    )
    assert missing_category_product.status_code == 400
    assert missing_category_product.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "category" in missing_category_product.json()["error"]["details"]

    duplicate_sku = client.post(
        f"{PRODUCTS_URL}{product.id}/variants/",
        {
            "sku": variant.sku,
            "pricing_type": "QUOTE",
            "sales_unit": "عدد",
        },
        format="json",
    )
    assert duplicate_sku.status_code == 400
    assert "sku" in duplicate_sku.json()["error"]["details"]

    duplicate_attribute = client.post(
        f"{CATEGORIES_URL}{category.id}/attributes/",
        {"name": "یک", "code": "same_code", "data_type": "TEXT"},
        format="json",
    )
    assert duplicate_attribute.status_code == 201
    second = client.post(
        f"{CATEGORIES_URL}{category.id}/attributes/",
        {"name": "دو", "code": "same_code", "data_type": "TEXT"},
        format="json",
    )
    assert second.status_code == 400
    assert second.json()["error"]["code"] == "VALIDATION_ERROR"

    missing_nested_product = client.get(
        f"{PRODUCTS_URL}{uuid.uuid4()}/variants/"
    )
    assert missing_nested_product.status_code == 404

    missing_nested_category = client.get(
        f"{CATEGORIES_URL}{uuid.uuid4()}/attributes/"
    )
    assert missing_nested_category.status_code == 404
