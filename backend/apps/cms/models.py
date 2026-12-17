from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.core.models import BaseModel


class TeamPortfolio(BaseModel):
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, allow_unicode=True)
    category_label = models.CharField(max_length=150)
    description = models.TextField(blank=True, default="")
    location = models.CharField(max_length=150, blank=True, default="")
    completion_year = models.PositiveIntegerField(null=True, blank=True)
    media_keys = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    sort_order = models.IntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "-created_at", "id"]

    def __str__(self):
        return self.title


class TeamService(BaseModel):
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, allow_unicode=True)
    summary = models.CharField(max_length=500, blank=True, default="")
    description = models.TextField(blank=True, default="")
    features = models.JSONField(default=list, blank=True)
    media_keys = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    sort_order = models.IntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "title", "id"]

    def __str__(self):
        return self.title


class TeamServiceLead(BaseModel):
    class Status(models.TextChoices):
        NEW = "NEW", "جدید"
        CONTACTED = "CONTACTED", "تماس گرفته‌شده"
        ARCHIVED = "ARCHIVED", "بایگانی‌شده"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="team_leads",
    )
    tracking_code = models.CharField(max_length=20, unique=True, db_index=True)
    service_type = models.CharField(max_length=200)
    project_city = models.CharField(max_length=100)
    area_sqm = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.NEW,
        db_index=True,
    )

    class Meta:
        ordering = ["-created_at", "id"]
        indexes = [
            models.Index(fields=["user", "status"], name="team_lead_user_status_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(area_sqm__gt=0),
                name="team_lead_area_positive",
            ),
        ]

    def __str__(self):
        return f"{self.service_type} - {self.project_city}"


TEAM_LEAD_STATUS_CHOICES = TeamServiceLead.Status.choices
