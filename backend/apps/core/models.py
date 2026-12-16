import uuid
from decimal import Decimal

from django.db import models


class UUIDModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True


class TimestampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class BaseModel(UUIDModel, TimestampedModel):
    class Meta:
        abstract = True


class SystemSetting(BaseModel):
    """Singleton settings row holding platform-level defaults."""

    SINGLETON_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")

    default_quote_validity_hours = models.PositiveIntegerField(default=48)
    deposit_percentage = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal("5.00")
    )
    max_active_specialist_requests_per_user = models.PositiveIntegerField(default=10)
    contract_template_html = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return "SystemSetting"

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=cls.SINGLETON_ID)
        return obj
