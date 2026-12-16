from django.db.models import Q

from apps.core.exceptions import NotFoundError, ValidationError

from .models import TeamPortfolio, TeamService, TeamServiceLead


def list_public_portfolio(params):
    queryset = TeamPortfolio.objects.filter(is_active=True)
    category = (params.get("category") or "").strip()
    if category:
        queryset = queryset.filter(category_label__iexact=category)
    location = (params.get("location") or "").strip()
    if location:
        queryset = queryset.filter(location__icontains=location)
    year = (params.get("year") or "").strip()
    if year:
        try:
            queryset = queryset.filter(completion_year=int(year))
        except ValueError as exc:
            message = "سال تکمیل پروژه معتبر نیست."
            raise ValidationError(
                detail=message, details={"year": [message]}
            ) from exc
    search = (params.get("search") or "").strip()
    if search:
        queryset = queryset.filter(
            Q(title__icontains=search) | Q(description__icontains=search)
        )
    return queryset.order_by("sort_order", "-created_at", "id")


def get_public_portfolio(slug):
    item = TeamPortfolio.objects.filter(slug=slug, is_active=True).first()
    if item is None:
        raise NotFoundError(detail="پروژه مورد نظر یافت نشد.")
    return item


def list_public_services():
    return TeamService.objects.filter(is_active=True).order_by(
        "sort_order", "title", "id"
    )


def get_public_service(slug):
    item = TeamService.objects.filter(slug=slug, is_active=True).first()
    if item is None:
        raise NotFoundError(detail="خدمت مورد نظر یافت نشد.")
    return item


def list_admin_portfolio(params):
    queryset = TeamPortfolio.objects.all()
    category = (params.get("category") or "").strip()
    if category:
        queryset = queryset.filter(category_label__iexact=category)
    search = (params.get("search") or "").strip()
    if search:
        queryset = queryset.filter(
            Q(title__icontains=search)
            | Q(slug__icontains=search)
            | Q(description__icontains=search)
        )
    return queryset.order_by("sort_order", "-created_at", "id")


def get_admin_portfolio(pk):
    item = TeamPortfolio.objects.filter(pk=pk).first()
    if item is None:
        raise NotFoundError(detail="پروژه مورد نظر یافت نشد.")
    return item


def list_admin_services():
    return TeamService.objects.all().order_by("sort_order", "title", "id")


def get_admin_service(pk):
    item = TeamService.objects.filter(pk=pk).first()
    if item is None:
        raise NotFoundError(detail="خدمت مورد نظر یافت نشد.")
    return item


def list_admin_leads(params):
    queryset = TeamServiceLead.objects.select_related("user")
    status_value = (params.get("status") or "").strip().upper()
    if status_value:
        if status_value not in TeamServiceLead.Status.values:
            message = "وضعیت سرنخ نامعتبر است."
            raise ValidationError(detail=message, details={"status": [message]})
        queryset = queryset.filter(status=status_value)
    search = (params.get("search") or "").strip()
    if search:
        queryset = queryset.filter(
            Q(service_type__icontains=search)
            | Q(project_city__icontains=search)
            | Q(description__icontains=search)
            | Q(user__phone_number__icontains=search)
            | Q(user__full_name__icontains=search)
        )
    return queryset.order_by("-created_at", "id")


def get_admin_lead(pk):
    lead = TeamServiceLead.objects.select_related("user").filter(pk=pk).first()
    if lead is None:
        raise NotFoundError(detail="سرنخ مورد نظر یافت نشد.")
    return lead
