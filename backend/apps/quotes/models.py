from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class QuoteRequest(BaseModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "در انتظار"
        PARTIALLY_ANSWERED = "PARTIALLY_ANSWERED", "پاسخ جزئی"
        ANSWERED = "ANSWERED", "پاسخ داده‌شده"
        CLOSED = "CLOSED", "بسته‌شده"
        EXPIRED = "EXPIRED", "منقضی‌شده"

    tracking_code = models.CharField(max_length=20, unique=True, db_index=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="quote_requests",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    customer_note = models.TextField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "id"]

    def __str__(self):
        return self.tracking_code


class QuoteRequestItem(BaseModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "در انتظار قیمت"
        QUOTED = "QUOTED", "قیمت‌گذاری‌شده"
        ACCEPTED = "ACCEPTED", "پذیرفته‌شده"
        REJECTED = "REJECTED", "ردشده"
        EXPIRED = "EXPIRED", "منقضی‌شده"

    quote_request = models.ForeignKey(
        QuoteRequest,
        on_delete=models.CASCADE,
        related_name="items",
    )
    variant = models.ForeignKey(
        "catalog.ProductVariant",
        on_delete=models.PROTECT,
        related_name="quote_items",
    )
    quantity = models.DecimalField(max_digits=10, decimal_places=3)
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    quoted_unit_price = models.BigIntegerField(null=True, blank=True)
    admin_note = models.TextField(null=True, blank=True)
    quoted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="quoted_items",
    )
    quoted_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True, db_index=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{self.quote_request_id}:{self.variant_id}"


QUOTE_REQUEST_STATUS_CHOICES = QuoteRequest.Status.choices
QUOTE_REQUEST_ITEM_STATUS_CHOICES = QuoteRequestItem.Status.choices
