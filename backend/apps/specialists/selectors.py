from uuid import UUID

from django.db import connection
from django.db.models import Prefetch, Q, TextField
from django.db.models.functions import Cast

from apps.core.exceptions import NotFoundError, ValidationError

from .models import (
    ProjectRequest,
    Specialist,
    SpecialistCategory,
    SpecialistPortfolioItem,
    SpecialistProposal,
)


def specialist_category_tree():
    categories = list(
        SpecialistCategory.objects.all().order_by("sort_order", "name", "id")
    )
    by_id = {category.id: category for category in categories}
    for category in categories:
        category.tree_children = []
    roots = []
    for category in categories:
        if category.parent_id is None:
            roots.append(category)
        elif category.parent_id in by_id:
            by_id[category.parent_id].tree_children.append(category)
    return roots


def _public_specialist_queryset():
    return (
        Specialist.objects.filter(is_active=True)
        .prefetch_related(
            "categories",
            Prefetch(
                "portfolio_items",
                queryset=SpecialistPortfolioItem.objects.order_by("created_at", "id"),
            ),
        )
    )


def list_public_specialists(params):
    queryset = _public_specialist_queryset()
    type_raw = (params.get("type") or params.get("specialist_type") or "").strip().upper()
    if type_raw:
        if type_raw not in Specialist.SpecialistType.values:
            message = "نوع متخصص باید ENGINEER یا CONTRACTOR باشد."
            raise ValidationError(
                detail=message, details={"type": [message]}
            )
        queryset = queryset.filter(specialist_type=type_raw)

    category_raw = (params.get("category") or "").strip()
    if category_raw:
        category = SpecialistCategory.objects.filter(slug=category_raw).first()
        if category is None:
            try:
                category_uuid = UUID(category_raw)
            except (ValueError, TypeError):
                category_uuid = None
            if category_uuid is not None:
                category = SpecialistCategory.objects.filter(pk=category_uuid).first()
        if category is None:
            message = "دسته‌بندی متخصص مورد نظر یافت نشد."
            raise ValidationError(detail=message, details={"category": [message]})
        queryset = queryset.filter(
            categories__path__startswith=category.path
        ).distinct()

    city_raw = (params.get("city") or "").strip()
    if city_raw:
        if connection.vendor == "postgresql":
            queryset = queryset.filter(operating_cities__contains=[city_raw])
        else:
            matching_ids = [
                pk
                for pk, cities in queryset.values_list("id", "operating_cities")
                if city_raw in (cities or [])
            ]
            queryset = queryset.filter(pk__in=matching_ids)

    search = (params.get("search") or "").strip()
    if search:
        if connection.vendor == "postgresql":
            queryset = (
                queryset.annotate(
                    _specialty_tags_text=Cast("specialty_tags", TextField())
                )
                .filter(
                    Q(full_name__icontains=search)
                    | Q(bio__icontains=search)
                    | Q(resume_summary__icontains=search)
                    | Q(_specialty_tags_text__icontains=search)
                )
                .distinct()
            )
        else:
            search_folded = search.casefold()
            matching_ids = []
            for pk, full_name, bio, resume_summary, tags in queryset.values_list(
                "id", "full_name", "bio", "resume_summary", "specialty_tags"
            ):
                tag_match = any(
                    isinstance(tag, str) and search_folded in tag.casefold()
                    for tag in (tags or [])
                )
                if (
                    search_folded in (full_name or "").casefold()
                    or search_folded in (bio or "").casefold()
                    or search_folded in (resume_summary or "").casefold()
                    or tag_match
                ):
                    matching_ids.append(pk)
            queryset = queryset.filter(pk__in=matching_ids)

    return queryset.order_by("-is_active", "full_name", "id")


def get_public_specialist(slug):
    specialist = (
        _public_specialist_queryset().filter(slug=slug).first()
    )
    if specialist is None:
        raise NotFoundError(detail="متخصص مورد نظر یافت نشد.")
    return specialist


def list_admin_categories():
    return SpecialistCategory.objects.all().order_by("sort_order", "name", "id")


def get_admin_category(pk):
    category = SpecialistCategory.objects.filter(pk=pk).first()
    if category is None:
        raise NotFoundError(detail="دسته‌بندی متخصص مورد نظر یافت نشد.")
    return category


def admin_specialist_queryset():
    return Specialist.objects.prefetch_related(
        "categories",
        Prefetch(
            "portfolio_items",
            queryset=SpecialistPortfolioItem.objects.order_by("created_at", "id"),
        ),
    )


def get_admin_specialist(pk):
    specialist = admin_specialist_queryset().filter(pk=pk).first()
    if specialist is None:
        raise NotFoundError(detail="متخصص مورد نظر یافت نشد.")
    return specialist


def _request_queryset():
    return ProjectRequest.objects.select_related(
        "employer", "specialist", "proposal"
    ).prefetch_related(
        "specialist__categories",
        "specialist__portfolio_items",
    )


def list_user_project_requests(user):
    return _request_queryset().filter(employer=user).order_by("-created_at", "id")


def get_user_project_request(user, request_id):
    project_request = (
        _request_queryset()
        .filter(pk=request_id, employer=user)
        .first()
    )
    if project_request is None:
        raise NotFoundError(detail="درخواست پروژه مورد نظر یافت نشد.")
    return project_request


def list_admin_project_requests(params):
    queryset = _request_queryset()
    status_value = (params.get("status") or "").strip().upper()
    if status_value:
        if status_value not in ProjectRequest.Status.values:
            message = "وضعیت درخواست نامعتبر است."
            raise ValidationError(detail=message, details={"status": [message]})
        queryset = queryset.filter(status=status_value)
    search = (params.get("search") or "").strip()
    if search:
        queryset = queryset.filter(
            Q(tracking_code__icontains=search)
            | Q(project_city__icontains=search)
            | Q(employer__phone_number__icontains=search)
            | Q(employer__full_name__icontains=search)
            | Q(specialist__full_name__icontains=search)
        ).distinct()
    return queryset.order_by("-created_at", "id")


def get_admin_project_request(request_id):
    project_request = _request_queryset().filter(pk=request_id).first()
    if project_request is None:
        raise NotFoundError(detail="درخواست پروژه مورد نظر یافت نشد.")
    return project_request
