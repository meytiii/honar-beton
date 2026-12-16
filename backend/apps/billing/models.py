from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from apps.core.models import BaseModel


class ContractSnapshotQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise TypeError("Contract snapshots are immutable and cannot be updated.")

    def delete(self):
        raise TypeError("Contract snapshots are immutable and cannot be deleted.")


class ContractSnapshotManager(models.Manager.from_queryset(ContractSnapshotQuerySet)):
    pass


class ContractSnapshot(BaseModel):
    order = models.OneToOneField(
        "orders.Order",
        on_delete=models.PROTECT,
        related_name="contract",
    )
    rendered_content_html = models.TextField()
    contract_data = models.JSONField(default=dict, blank=True)
    contract_total_snapshot = models.BigIntegerField()
    deposit_amount_snapshot = models.BigIntegerField()
    accepted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="accepted_contracts",
    )
    accepted_at = models.DateTimeField()
    acceptor_ip = models.GenericIPAddressField(null=True, blank=True)
    acceptor_user_agent = models.TextField(blank=True, default="")

    objects = ContractSnapshotManager()

    class Meta:
        ordering = ["-accepted_at", "id"]

    def __str__(self):
        return f"ContractSnapshot({self.order_id})"

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError("Accepted contract snapshots are immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Accepted contract snapshots are immutable.")


class PaymentRecord(BaseModel):
    class PaymentType(models.TextChoices):
        ONLINE_DEPOSIT = "ONLINE_DEPOSIT", "بیعانه آنلاین"
        MANUAL_CASH = "MANUAL_CASH", "نقدی"
        MANUAL_BANK_TRANSFER = "MANUAL_BANK_TRANSFER", "کارت به کارت / انتقال بانکی"
        MANUAL_CHECK = "MANUAL_CHECK", "چک"
        MANUAL_INSTALLMENT = "MANUAL_INSTALLMENT", "اقساط"

    class Status(models.TextChoices):
        PENDING = "PENDING", "در انتظار"
        VERIFIED = "VERIFIED", "تأییدشده"
        FAILED = "FAILED", "ناموفق"
        BOUNCED = "BOUNCED", "برگشتی"

    ONLINE_TYPES = (PaymentType.ONLINE_DEPOSIT,)
    MANUAL_TYPES = (
        PaymentType.MANUAL_CASH,
        PaymentType.MANUAL_BANK_TRANSFER,
        PaymentType.MANUAL_CHECK,
        PaymentType.MANUAL_INSTALLMENT,
    )

    order = models.ForeignKey(
        "orders.Order",
        on_delete=models.PROTECT,
        related_name="payments",
    )
    payment_type = models.CharField(max_length=30, choices=PaymentType.choices)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    amount = models.BigIntegerField()
    gateway_name = models.CharField(max_length=50, null=True, blank=True)
    gateway_authority = models.CharField(
        max_length=150, null=True, blank=True, unique=True
    )
    reference_number = models.CharField(max_length=150, null=True, blank=True)
    check_due_date = models.DateField(null=True, blank=True)
    attachment_key = models.CharField(max_length=500, null=True, blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="recorded_payments",
    )
    notes = models.TextField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [
            models.Index(
                fields=["order", "status"], name="payment_order_status_idx"
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0),
                name="payment_amount_positive",
            ),
        ]

    def __str__(self):
        return f"{self.payment_type}:{self.amount}"


PAYMENT_TYPE_CHOICES = PaymentRecord.PaymentType.choices
PAYMENT_STATUS_CHOICES = PaymentRecord.Status.choices
