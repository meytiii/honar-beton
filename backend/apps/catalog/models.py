from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.core.models import BaseModel


class Category(BaseModel):
    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="children",
    )
    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=180, unique=True, allow_unicode=True)
    path = models.CharField(max_length=500, db_index=True, editable=False, default="")
    sort_order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if self._state.adding:
            prefix = self.parent.path if self.parent_id else "/"
            self.path = f"{prefix}{self.id}/"
        super().save(*args, **kwargs)


class CategoryAttribute(BaseModel):
    class DataType(models.TextChoices):
        TEXT = "TEXT", "متن"
        INTEGER = "INTEGER", "عدد صحیح"
        DECIMAL = "DECIMAL", "عدد اعشاری"
        SELECT = "SELECT", "انتخابی"
        BOOLEAN = "BOOLEAN", "بولی"

    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name="attributes",
    )
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=100)
    data_type = models.CharField(max_length=10, choices=DataType.choices)
    options = models.JSONField(null=True, blank=True)
    unit_label = models.CharField(max_length=30, null=True, blank=True)
    is_required = models.BooleanField(default=False)
    is_filterable = models.BooleanField(default=True)

    class Meta:
        ordering = ["category_id", "code"]
        constraints = [
            models.UniqueConstraint(
                fields=["category", "code"],
                name="uniq_category_attribute_code",
            )
        ]

    def __str__(self):
        return f"{self.category_id}:{self.code}"


class Product(BaseModel):
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
    )
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=280, unique=True, allow_unicode=True)
    description = models.TextField(blank=True, default="")
    specifications = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-created_at", "id"]
        indexes = [
            models.Index(
                fields=["category", "is_active"],
                name="catalog_prod_cat_active_idx",
            )
        ]

    def __str__(self):
        return self.name


class ProductMedia(BaseModel):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="media",
    )
    file_key = models.CharField(max_length=500)
    is_primary = models.BooleanField(default=False)
    sort_order = models.IntegerField(default=0)

    class Meta:
        ordering = ["-is_primary", "sort_order", "created_at"]

    def __str__(self):
        return self.file_key


class ProductVariant(BaseModel):
    class PricingType(models.TextChoices):
        FIXED = "FIXED", "قیمت ثابت"
        QUOTE = "QUOTE", "استعلامی"

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="variants",
    )
    sku = models.CharField(max_length=100, unique=True, db_index=True)
    variant_name = models.CharField(max_length=150, default="پیش‌فرض", blank=True)
    pricing_type = models.CharField(max_length=10, choices=PricingType.choices)
    fixed_price = models.BigIntegerField(null=True, blank=True)
    sales_unit = models.CharField(max_length=50)
    allow_decimal_quantity = models.BooleanField(default=False)
    package_step = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        default=Decimal("1.000"),
    )
    min_order_quantity = models.DecimalField(
        max_digits=10,
        decimal_places=3,
        null=True,
        blank=True,
    )
    stock_quantity = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        null=True,
        blank=True,
    )
    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)

    class Meta:
        ordering = ["-is_default", "sku"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(
                        pricing_type="FIXED",
                        fixed_price__isnull=False,
                        fixed_price__gt=0,
                    )
                    | Q(pricing_type="QUOTE", fixed_price__isnull=True)
                ),
                name="catalog_variant_price_rule",
            ),
            models.CheckConstraint(
                condition=Q(package_step__gt=0),
                name="catalog_variant_package_step_positive",
            ),
            models.CheckConstraint(
                condition=Q(min_order_quantity__isnull=True)
                | Q(min_order_quantity__gt=0),
                name="catalog_variant_moq_positive",
            ),
            models.CheckConstraint(
                condition=Q(stock_quantity__isnull=True)
                | Q(stock_quantity__gte=0),
                name="catalog_variant_stock_nonnegative",
            ),
        ]

    def __str__(self):
        return self.sku


class ImportJob(BaseModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "در انتظار"
        VALIDATING = "VALIDATING", "در حال اعتبارسنجی"
        PREVIEW_READY = "PREVIEW_READY", "آماده پیش‌نمایش"
        PROCESSING = "PROCESSING", "در حال پردازش"
        COMPLETED = "COMPLETED", "تکمیل‌شده"
        FAILED = "FAILED", "ناموفق"

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="catalog_import_jobs",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="import_jobs",
    )
    file_key = models.CharField(max_length=500)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    summary = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.category_id}:{self.status}"


PRODUCT_VARIANT_PRICING_TYPE_CHOICES = ProductVariant.PricingType.choices
