from decimal import Decimal

import uuid

import pytest

from apps.accounts.models import AuditLog
from apps.catalog import services
from apps.catalog.models import Product, ProductVariant
from apps.core.exceptions import ValidationError

from .helpers import client_for, make_category, make_product, make_staff

pytestmark = pytest.mark.django_db

PRODUCT_URL = "/api/v1/admin/catalog/products/"


@pytest.fixture
def admin_client():
    return client_for(make_staff("ContentManager", "09130000020"))


@pytest.fixture
def category():
    return make_category("دسته تست", "test-category")


def test_product_creation_auto_creates_default_variant(admin_client, category):
    response = admin_client.post(
        PRODUCT_URL,
        {"category": str(category.id), "name": "محصول تک‌واریانتی"},
        format="json",
    )
    assert response.status_code == 201
    data = response.json()
    assert len(data["variants"]) == 1
    variant_data = data["variants"][0]
    assert variant_data["is_default"] is True
    assert variant_data["pricing_type"] == "QUOTE"
    assert variant_data["fixed_price"] is None
    assert variant_data["variant_name"] == "پیش‌فرض"
    assert variant_data["sku"].startswith("AUTO-")
    assert ProductVariant.objects.filter(product_id=data["id"]).count() == 1


def test_explicit_variants_use_toman_bigint_and_validate_payload(admin_client, category):
    response = admin_client.post(
        PRODUCT_URL,
        {
            "category": str(category.id),
            "name": "محصول چندواریانتی",
            "variants": [
                {
                    "sku": "SKU-CR-60",
                    "variant_name": "کروم 60x60",
                    "pricing_type": "FIXED",
                    "fixed_price": 5_000_000_000,
                    "sales_unit": "مترمربع",
                    "allow_decimal_quantity": True,
                    "package_step": "1.200",
                    "min_order_quantity": "10.000",
                    "stock_quantity": "25.500",
                },
                {
                    "sku": "SKU-Q-60",
                    "variant_name": "استعلامی",
                    "pricing_type": "QUOTE",
                    "sales_unit": "عدد",
                },
            ],
        },
        format="json",
    )
    assert response.status_code == 201
    data = response.json()
    assert len(data["variants"]) == 2
    fixed = ProductVariant.objects.get(sku="SKU-CR-60")
    assert fixed.fixed_price == 5_000_000_000
    assert fixed.package_step == Decimal("1.200")
    assert fixed.min_order_quantity == Decimal("10.000")
    assert fixed.stock_quantity == Decimal("25.500")
    assert fixed.is_default is True
    quote = ProductVariant.objects.get(sku="SKU-Q-60")
    assert quote.pricing_type == "QUOTE"
    assert quote.fixed_price is None
    assert quote.is_default is False

    duplicate = admin_client.post(
        PRODUCT_URL,
        {
            "category": str(category.id),
            "name": "تکراری",
            "variants": [
                {"sku": "DUP-1", "pricing_type": "QUOTE", "sales_unit": "عدد"},
                {"sku": "DUP-1", "pricing_type": "QUOTE", "sales_unit": "عدد"},
            ],
        },
        format="json",
    )
    assert duplicate.status_code == 400
    assert "variants" in duplicate.json()["error"]["details"]


@pytest.mark.parametrize(
    "payload,field",
    [
        (
            {
                "sku": "BAD-1",
                "pricing_type": "FIXED",
                "fixed_price": None,
                "sales_unit": "عدد",
            },
            "fixed_price",
        ),
        (
            {
                "sku": "BAD-2",
                "pricing_type": "FIXED",
                "fixed_price": 0,
                "sales_unit": "عدد",
            },
            "fixed_price",
        ),
        (
            {
                "sku": "BAD-3",
                "pricing_type": "QUOTE",
                "fixed_price": 100,
                "sales_unit": "عدد",
            },
            "fixed_price",
        ),
        (
            {
                "sku": "BAD-4",
                "pricing_type": "FIXED",
                "fixed_price": 100,
                "sales_unit": "عدد",
                "package_step": "0",
            },
            "package_step",
        ),
        (
            {
                "sku": "BAD-5",
                "pricing_type": "FIXED",
                "fixed_price": 100,
                "sales_unit": "عدد",
                "min_order_quantity": "0",
            },
            "min_order_quantity",
        ),
        (
            {
                "sku": "BAD-6",
                "pricing_type": "FIXED",
                "fixed_price": 100,
                "sales_unit": "عدد",
                "stock_quantity": "-1",
            },
            "stock_quantity",
        ),
        (
            {
                "sku": "SKU WITH SPACE",
                "pricing_type": "FIXED",
                "fixed_price": 100,
                "sales_unit": "عدد",
            },
            "sku",
        ),
    ],
)
def test_variant_validation_errors(admin_client, category, payload, field):
    product = make_product(category, "محصول", f"product-{payload['sku'][:3]}-{field}")
    response = admin_client.post(
        f"{PRODUCT_URL}{product.id}/variants/",
        payload,
        format="json",
    )
    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert field in error["details"]


def test_variant_nested_crud_default_promotion_and_audit(admin_client, category):
    product_resp = admin_client.post(
        PRODUCT_URL,
        {"category": str(category.id), "name": "محصول واریانت"},
        format="json",
    )
    product = Product.objects.get(pk=product_resp.json()["id"])
    base_url = f"{PRODUCT_URL}{product.id}/variants/"
    default_variant = product.variants.get()

    created = admin_client.post(
        base_url,
        {
            "sku": "SKU-NEW",
            "variant_name": "طلایی",
            "pricing_type": "FIXED",
            "fixed_price": 2500000,
            "sales_unit": "مترمربع",
            "allow_decimal_quantity": True,
            "package_step": "1.200",
        },
        format="json",
    )
    assert created.status_code == 201
    second_id = created.json()["id"]
    assert created.json()["is_default"] is False

    duplicate_sku = admin_client.post(
        base_url,
        {
            "sku": "SKU-NEW",
            "pricing_type": "QUOTE",
            "sales_unit": "عدد",
        },
        format="json",
    )
    assert duplicate_sku.status_code == 400
    assert "sku" in duplicate_sku.json()["error"]["details"]

    make_default = admin_client.patch(
        f"{base_url}{second_id}/",
        {"is_default": True},
        format="json",
    )
    assert make_default.status_code == 200
    assert make_default.json()["is_default"] is True
    default_variant.refresh_from_db()
    assert default_variant.is_default is False

    updated = admin_client.patch(
        f"{base_url}{second_id}/",
        {"fixed_price": 3000000},
        format="json",
    )
    assert updated.status_code == 200
    assert updated.json()["fixed_price"] == 3000000

    delete_default = admin_client.delete(f"{base_url}{second_id}/")
    assert delete_default.status_code == 204
    default_variant.refresh_from_db()
    assert default_variant.is_default is True

    delete_last = admin_client.delete(f"{base_url}{default_variant.id}/")
    assert delete_last.status_code == 409
    assert delete_last.json()["error"]["code"] == "CONFLICT"

    actions = set(
        AuditLog.objects.filter(entity_type="ProductVariant").values_list(
            "action", flat=True
        )
    )
    assert {"product_variant.create", "product_variant.update", "product_variant.delete"} <= actions


def test_quantity_rounding_moq_and_decimal_rules(category):
    def make_variant(**kwargs):
        data = {
            "sku": f"Q-{ProductVariant.objects.count()}-{len(kwargs)}",
            "pricing_type": "QUOTE",
            "fixed_price": None,
            "sales_unit": "مترمربع",
        }
        data.update(kwargs)
        product = make_product(
            category,
            "محصول مقدار",
            f"qty-{ProductVariant.objects.count()}-{data['sku']}",
            variants=[data],
        )
        return product.variants.get()

    rounded = make_variant(
        allow_decimal_quantity=True,
        package_step=Decimal("1.200"),
        min_order_quantity=Decimal("10.000"),
    )
    assert services.calculate_effective_quantity(rounded, "14.300") == (
        Decimal("14.400"),
        True,
    )
    assert services.calculate_effective_quantity(rounded, "14.4") == (
        Decimal("14.400"),
        False,
    )
    assert services.calculate_effective_quantity(rounded, 12) == (
        Decimal("12.000"),
        False,
    )
    assert services.calculate_effective_quantity(rounded, 1) == (
        Decimal("10.800"),
        True,
    )
    assert services.calculate_effective_quantity(rounded, 10) == (
        Decimal("10.800"),
        True,
    )

    integer_only = make_variant(
        allow_decimal_quantity=False,
        package_step=Decimal("1.000"),
        min_order_quantity=None,
    )
    assert services.calculate_effective_quantity(integer_only, 3) == (
        Decimal("3.000"),
        False,
    )
    with pytest.raises(ValidationError) as exc_info:
        services.calculate_effective_quantity(integer_only, "1.5")
    assert "quantity" in exc_info.value.details

    unit_step = make_variant(
        allow_decimal_quantity=True,
        package_step=Decimal("1.000"),
        min_order_quantity=None,
    )
    assert services.calculate_effective_quantity(unit_step, "5.5") == (
        Decimal("6.000"),
        True,
    )

    moq_decimal = make_variant(
        allow_decimal_quantity=True,
        package_step=Decimal("1.000"),
        min_order_quantity=Decimal("2.500"),
    )
    assert services.calculate_effective_quantity(moq_decimal, 1) == (
        Decimal("3.000"),
        True,
    )

    for bad_quantity in (0, -2, "abc", "1.2345", None, ""):
        with pytest.raises(ValidationError):
            services.calculate_effective_quantity(rounded, bad_quantity)
