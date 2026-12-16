import io
from decimal import Decimal

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings

from apps.accounts.models import AdminRole, AuditLog, User
from apps.accounts.phone import normalize_phone
from apps.catalog.models import Category, CategoryAttribute, Product, ProductVariant
from apps.cms.models import TeamPortfolio, TeamService
from apps.specialists.models import Specialist, SpecialistCategory

pytestmark = pytest.mark.django_db


def _run_seed(*args):
    return call_command("seed_demo_data", *args, stdout=io.StringIO())


def _counts():
    return {
        "roles": AdminRole.objects.count(),
        "users": User.objects.count(),
        "categories": Category.objects.count(),
        "attributes": CategoryAttribute.objects.count(),
        "products": Product.objects.count(),
        "variants": ProductVariant.objects.count(),
        "spec_categories": SpecialistCategory.objects.count(),
        "specialists": Specialist.objects.count(),
        "portfolios": TeamPortfolio.objects.count(),
        "services": TeamService.objects.count(),
    }


def test_seed_demo_data_requires_force_when_debug_false():
    with override_settings(DEBUG=False):
        with pytest.raises(CommandError):
            _run_seed()


@override_settings(DEBUG=True)
def test_seed_demo_data_runs_without_force_when_debug_true():
    _run_seed()
    assert User.objects.filter(phone_number=normalize_phone("09120000000")).exists()


def test_seed_demo_data_is_idempotent_and_populates_all_sections():
    _run_seed("--force")
    first_counts = _counts()
    audit_count = AuditLog.objects.count()

    _run_seed("--force")
    assert _counts() == first_counts
    assert AuditLog.objects.count() == audit_count

    expected_accounts = {
        "09120000000": "SuperAdmin",
        "09120000001": "SalesManager",
        "09120000002": "OrderOperator",
        "09120000003": "ContentManager",
    }
    for phone, role_name in expected_accounts.items():
        user = User.objects.select_related("role").get(
            phone_number=normalize_phone(phone)
        )
        assert user.is_staff is True
        assert user.is_active is True
        assert user.role.name == role_name
    assert User.objects.get(
        phone_number=normalize_phone("09120000000")
    ).is_superuser is True

    assert Category.objects.filter(slug="beton-amade", parent__slug="beton").exists()
    assert Category.objects.filter(slug="beton", parent__slug="masaleh-sakhtemani").exists()
    assert CategoryAttribute.objects.filter(category__slug="beton-amade").count() == 3
    assert CategoryAttribute.objects.filter(category__slug="milgard-ajdar").count() == 3

    pricing_types = set(ProductVariant.objects.values_list("pricing_type", flat=True))
    assert {"FIXED", "QUOTE"} <= pricing_types
    assert ProductVariant.objects.filter(
        pricing_type="FIXED", min_order_quantity__isnull=False
    ).exists()
    assert ProductVariant.objects.filter(package_step__gt=1).exists()
    fixed_variant = ProductVariant.objects.get(sku="DEMO-CONC-C30")
    assert fixed_variant.package_step == Decimal("0.500")
    assert fixed_variant.min_order_quantity == Decimal("5.000")

    specialists = list(Specialist.objects.prefetch_related("categories"))
    assert len(specialists) == 3
    assert any(specialist.categories.count() >= 2 for specialist in specialists)
    assert all(specialist.operating_cities for specialist in specialists)
    assert all(specialist.internal_phone for specialist in specialists)

    assert TeamPortfolio.objects.count() == 2
    assert TeamService.objects.count() == 2
