from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.core.models import BaseModel


class SpecialistCategory(BaseModel):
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

    class Meta:
        ordering = ["sort_order", "name", "id"]
        verbose_name_plural = "specialist categories"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if self._state.adding:
            prefix = self.parent.path if self.parent_id else "/"
            self.path = f"{prefix}{self.id}/"
        super().save(*args, **kwargs)


class Specialist(BaseModel):
    class SpecialistType(models.TextChoices):
        ENGINEER = "ENGINEER", "مهندس"
        CONTRACTOR = "CONTRACTOR", "پیمانکار"

    full_name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=180, unique=True, allow_unicode=True)
    specialist_type = models.CharField(
        max_length=20, choices=SpecialistType.choices, db_index=True
    )
    categories = models.ManyToManyField(
        SpecialistCategory, related_name="specialists", blank=True
    )
    operating_cities = models.JSONField(default=list, blank=True)
    bio = models.TextField(blank=True, default="")
    specialty_tags = models.JSONField(default=list, blank=True)
    experience_years = models.PositiveIntegerField(default=0)
    resume_summary = models.TextField(blank=True, default="")
    avatar_key = models.CharField(max_length=500, null=True, blank=True)
    internal_phone = models.CharField(max_length=15, null=True, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["-is_active", "full_name", "id"]
        indexes = [
            models.Index(
                fields=["specialist_type", "is_active"],
                name="specialist_type_active_idx",
            ),
        ]

    def __str__(self):
        return self.full_name


class SpecialistPortfolioItem(BaseModel):
    specialist = models.ForeignKey(
        Specialist,
        on_delete=models.CASCADE,
        related_name="portfolio_items",
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, default="")
    city = models.CharField(max_length=100, blank=True, default="")
    media_keys = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return self.title


class ProjectRequest(BaseModel):
    class Status(models.TextChoices):
        SUBMITTED = "SUBMITTED", "ثبت‌شده"
        UNDER_REVIEW = "UNDER_REVIEW", "در حال بررسی"
        PROPOSAL_RECEIVED = "PROPOSAL_RECEIVED", "پیشنهاد دریافت‌شده"
        SELECTED = "SELECTED", "انتخاب‌شده"
        REJECTED_BY_EMPLOYER = "REJECTED_BY_EMPLOYER", "ردشده توسط کارفرما"
        CANCELLED = "CANCELLED", "لغوشده"

    ACTIVE_STATUSES = (
        Status.SUBMITTED,
        Status.UNDER_REVIEW,
        Status.PROPOSAL_RECEIVED,
    )
    FINAL_STATUSES = (
        Status.SELECTED,
        Status.REJECTED_BY_EMPLOYER,
        Status.CANCELLED,
    )

    tracking_code = models.CharField(max_length=20, unique=True, db_index=True)
    employer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="project_requests",
    )
    specialist = models.ForeignKey(
        Specialist,
        on_delete=models.PROTECT,
        related_name="project_requests",
    )
    project_city = models.CharField(max_length=100)
    property_type = models.CharField(max_length=100)
    area_sqm = models.DecimalField(max_digits=10, decimal_places=2)
    operation_type = models.CharField(max_length=200)
    description = models.TextField(blank=True, default="")
    attachments = models.JSONField(default=list, blank=True)
    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.SUBMITTED,
        db_index=True,
    )

    class Meta:
        ordering = ["-created_at", "id"]
        indexes = [
            models.Index(
                fields=["employer", "status"], name="projreq_employer_status_idx"
            ),
            models.Index(
                fields=["specialist", "status"], name="projreq_specialist_status_idx"
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(area_sqm__gt=0),
                name="project_request_area_positive",
            ),
        ]

    def __str__(self):
        return self.tracking_code


class SpecialistProposal(BaseModel):
    project_request = models.OneToOneField(
        ProjectRequest,
        on_delete=models.CASCADE,
        related_name="proposal",
    )
    proposed_price = models.BigIntegerField()
    estimated_duration = models.CharField(max_length=100)
    execution_terms = models.TextField(blank=True, default="")
    admin_notes = models.TextField(blank=True, default="")
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="submitted_specialist_proposals",
    )

    class Meta:
        ordering = ["-created_at", "id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(proposed_price__gt=0),
                name="specialist_proposal_price_positive",
            ),
        ]

    def __str__(self):
        return f"Proposal({self.project_request_id})"


SPECIALIST_TYPE_CHOICES = Specialist.SpecialistType.choices
PROJECT_REQUEST_STATUS_CHOICES = ProjectRequest.Status.choices
