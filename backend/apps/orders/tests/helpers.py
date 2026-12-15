import uuid
from decimal import Decimal

from apps.catalog.models import Product, ProductVariant
from apps.catalog.tests.helpers import (
    client_for,
    make_category,
    make_customer,
    make_staff,
)


def make_variant(
    category,
    *,
    sku=None,
    pricing_type="FIXED",
    fixed_price=100000,
    allow_decimal=False,
    package_step="1.000",
    moq=None,
    stock=None,
    variant_name="پیش‌فرض",
    product_name=None,
    is_active=True,
    product_active=True,
):
    sku = sku or f"SKU-{uuid.uuid4().hex[:8].upper()}"
    product = Product.objects.create(
        category=category,
        name=product_name or f"محصول {sku}",
        slug=f"product-{uuid.uuid4().hex[:10]}",
        description="",
        specifications={},
        is_active=product_active,
    )
    if pricing_type == "QUOTE":
        fixed_price = None
    variant = ProductVariant.objects.create(
        product=product,
        sku=sku,
        variant_name=variant_name,
        pricing_type=pricing_type,
        fixed_price=fixed_price,
        sales_unit="مترمربع",
        allow_decimal_quantity=allow_decimal,
        package_step=Decimal(str(package_step)),
        min_order_quantity=Decimal(str(moq)) if moq is not None else None,
        stock_quantity=Decimal(str(stock)) if stock is not None else None,
        is_active=is_active,
        is_default=True,
    )
    return variant


def make_quoted_item(
    admin,
    customer,
    variant,
    *,
    quantity="2",
    price=450000,
    validity_hours=24,
    note=None,
):
    from apps.quotes import services as quote_services

    quote = quote_services.submit_quote_request(
        user=customer,
        items=[{"variant": variant, "quantity": quantity}],
    )
    item = quote.items.first()
    if price is not None:
        quote_services.respond_quote_item(
            actor=admin,
            quote_request_id=quote.id,
            item_id=item.id,
            quoted_unit_price=price,
            validity_hours=validity_hours,
            admin_note=note,
        )
        item.refresh_from_db()
    return quote, item


def add_cart_item(client, variant, quantity):
    return client.post(
        "/api/v1/cart/items/",
        {"variant_id": str(variant.id), "quantity": str(quantity)},
        format="json",
    )


def post_order(client, *, key, shipping_method="CUSTOMER_PICKUP", shipping_address=None):
    body = {"shipping_method": shipping_method}
    if shipping_address is not None:
        body["shipping_address"] = shipping_address
    return client.post(
        "/api/v1/orders/",
        body,
        format="json",
        HTTP_IDEMPOTENCY_KEY=key,
    )
