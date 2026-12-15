from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.core.models import BaseModel


class Cart(BaseModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="cart",
    )

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return str(self.user_id)


class CartItem(BaseModel):
    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,
        related_name="items",
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.PROTECT,
        related_name="cart_items",
    )
    requested_quantity = models.DecimalField(max_digits=10, decimal_places=3)
    effective_quantity = models.DecimalField(max_digits=10, decimal_places=3)
    unit_price_snapshot = models.BigIntegerField(null=True, blank=True)
    quote_item = models.ForeignKey(
        "quotes.QuoteRequestItem",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="cart_items",
    )

    class Meta:
        ordering = ["created_at", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["cart", "variant"],
                condition=Q(quote_item__isnull=True),
                name="uniq_cart_fixed_variant",
            ),
            models.UniqueConstraint(
                fields=["cart", "quote_item"],
                condition=Q(quote_item__isnull=False),
                name="uniq_cart_quote_item",
            ),
        ]


class Order(BaseModel):
    class Status(models.TextChoices):
        AWAITING_SHIPPING_QUOTE = "AWAITING_SHIPPING_QUOTE", "در انتظار اعلام کرایه ارسال"
        AWAITING_CONTRACT_ACCEPTANCE = "AWAITING_CONTRACT_ACCEPTANCE", "در انتظار پذیرش قرارداد"
        AWAITING_DEPOSIT_PAYMENT = "AWAITING_DEPOSIT_PAYMENT", "در انتظار پرداخت بیعانه"
        DEPOSIT_PAID_IN_PROGRESS = "DEPOSIT_PAID_IN_PROGRESS", "بیعانه پرداخت‌شده و در حال انجام"
        COMPLETED = "COMPLETED", "تکمیل‌شده"
        CANCELLED = "CANCELLED", "لغوشده"

    class ShippingMethod(models.TextChoices):
        CUSTOMER_PICKUP = "CUSTOMER_PICKUP", "تحویل حضوری"
        COMPANY_DELIVERY = "COMPANY_DELIVERY", "ارسال با شرکت"

    order_number = models.CharField(max_length=20, unique=True, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="orders",
    )
    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.AWAITING_CONTRACT_ACCEPTANCE,
        db_index=True,
    )
    shipping_method = models.CharField(max_length=20, choices=ShippingMethod.choices)
    shipping_address = models.JSONField(default=dict, blank=True)
    shipping_cost = models.BigIntegerField(default=0)
    shipping_note = models.TextField(null=True, blank=True)
    items_subtotal = models.BigIntegerField(default=0)
    total_amount = models.BigIntegerField(default=0)
    deposit_amount = models.BigIntegerField(default=0)
    paid_amount = models.BigIntegerField(default=0)
    remaining_balance = models.BigIntegerField(default=0)

    class Meta:
        ordering = ["-created_at", "id"]
        indexes = [
            models.Index(fields=["user", "status"], name="order_user_status_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(shipping_cost__gte=0),
                name="order_shipping_cost_nonnegative",
            ),
        ]

    def __str__(self):
        return self.order_number


class OrderItem(BaseModel):
    class PricingSource(models.TextChoices):
        FIXED = "FIXED", "قیمت ثابت"
        QUOTE = "QUOTE", "استعلامی"

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.PROTECT,
        related_name="order_items",
    )
    product_name_snapshot = models.CharField(max_length=255)
    variant_name_snapshot = models.CharField(max_length=150)
    sku_snapshot = models.CharField(max_length=100)
    sales_unit_snapshot = models.CharField(max_length=50)
    pricing_source = models.CharField(max_length=10, choices=PricingSource.choices)
    source_quote_item = models.ForeignKey(
        "quotes.QuoteRequestItem",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="order_items",
    )
    quote_expires_at = models.DateTimeField(null=True, blank=True)
    quantity = models.DecimalField(max_digits=10, decimal_places=3)
    unit_price = models.BigIntegerField()
    line_total = models.BigIntegerField()

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{self.order_id}:{self.sku_snapshot}"


class OrderRevisionLog(BaseModel):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="revision_logs",
    )
    edited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="order_revisions",
    )
    reason = models.TextField()
    previous_snapshot = models.JSONField()
    new_snapshot = models.JSONField()

    class Meta:
        ordering = ["-created_at", "id"]


ORDER_STATUS_CHOICES = Order.Status.choices
ORDER_SHIPPING_METHOD_CHOICES = Order.ShippingMethod.choices
ORDER_ITEM_PRICING_SOURCE_CHOICES = OrderItem.PricingSource.choices
