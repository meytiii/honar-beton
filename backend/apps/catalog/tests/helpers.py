import uuid

from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import AdminRole, User
from apps.accounts.permissions import BUILTIN_ROLE_PERMISSIONS
from apps.catalog.models import Category, Product, ProductVariant


def client_for(user):
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(user)}")
    return client


def make_staff(role_name, phone):
    role, _ = AdminRole.objects.get_or_create(
        name=role_name,
        defaults={"permissions": BUILTIN_ROLE_PERMISSIONS.get(role_name, [])},
    )
    return User.objects.create_user(phone_number=phone, role=role, is_staff=True)


def make_customer(phone):
    return User.objects.create_user(phone_number=phone)


def make_category(name, slug, *, parent=None, sort_order=0, is_active=True):
    return Category.objects.create(
        name=name,
        slug=slug,
        parent=parent,
        sort_order=sort_order,
        is_active=is_active,
    )


def make_product(
    category,
    name,
    slug,
    *,
    specifications=None,
    is_active=True,
    description="",
    variants=None,
):
    product = Product.objects.create(
        category=category,
        name=name,
        slug=slug,
        description=description,
        specifications=specifications or {},
        is_active=is_active,
    )
    variant_specs = variants or [
        {
            "sku": f"SKU-{uuid.uuid4().hex[:10].upper()}",
            "pricing_type": "FIXED",
            "fixed_price": 100000,
            "is_default": True,
        }
    ]
    for index, data in enumerate(variant_specs):
        payload = {
            "variant_name": "پیش‌فرض" if not data.get("variant_name") else data["variant_name"],
            "pricing_type": "FIXED",
            "fixed_price": 100000,
            "sales_unit": "عدد",
            "is_default": index == 0,
        }
        payload.update(data)
        ProductVariant.objects.create(product=product, **payload)
    return product
