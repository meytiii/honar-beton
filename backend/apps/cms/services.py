import secrets
from decimal import Decimal, InvalidOperation

from django.db import IntegrityError, transaction

from apps.accounts.services import get_client_ip, record_audit_log
from apps.core.exceptions import NotFoundError, ValidationError

from .models import TeamPortfolio, TeamService, TeamServiceLead


def _audit(*, actor, action, entity_type, entity_id, before, after, request=None):
    record_audit_log(
        actor=actor,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        changes={"before": before, "after": after},
        ip_address=get_client_ip(request),
    )


def _clean_text(value, field, max_length=None, required=False):
    if value is None:
        text = ""
    else:
        text = str(value).strip()
    if required and not text:
        message = f"فیلد {field} الزامی است."
        raise ValidationError(detail=message, details={field: [message]})
    if not text:
        return ""
    if max_length is not None and len(text) > max_length:
        message = f"طول {field} نباید بیشتر از {max_length} کاراکتر باشد."
        raise ValidationError(detail=message, details={field: [message]})
    return text


def _normalize_string_list(value, field, *, max_items=50, max_length=500):
    if value is None:
        return []
    if not isinstance(value, (list, tuple)):
        message = f"فیلد {field} باید آرایه‌ای از رشته‌ها باشد."
        raise ValidationError(detail=message, details={field: [message]})
    if len(value) > max_items:
        message = f"تعداد مقادیر {field} نباید بیشتر از {max_items} باشد."
        raise ValidationError(detail=message, details={field: [message]})
    result = []
    seen = set()
    for item in value:
        if not isinstance(item, str):
            message = f"مقادیر {field} باید رشته باشند."
            raise ValidationError(detail=message, details={field: [message]})
        text = item.strip()
        if not text or text in seen:
            continue
        if len(text) > max_length:
            message = f"طول هر مقدار {field} نباید بیشتر از {max_length} کاراکتر باشد."
            raise ValidationError(detail=message, details={field: [message]})
        seen.add(text)
        result.append(text)
    return result


def _portfolio_snapshot(item):
    return {
        "id": str(item.id),
        "title": item.title,
        "slug": item.slug,
        "category_label": item.category_label,
        "description": item.description,
        "location": item.location,
        "completion_year": item.completion_year,
        "media_keys": list(item.media_keys or []),
        "is_active": item.is_active,
        "sort_order": item.sort_order,
    }


def _service_snapshot(item):
    return {
        "id": str(item.id),
        "title": item.title,
        "slug": item.slug,
        "summary": item.summary,
        "description": item.description,
        "features": list(item.features or []),
        "media_keys": list(item.media_keys or []),
        "is_active": item.is_active,
        "sort_order": item.sort_order,
    }


def _lead_snapshot(lead):
    return {
        "id": str(lead.id),
        "tracking_code": lead.tracking_code,
        "user": str(lead.user_id),
        "service_type": lead.service_type,
        "project_city": lead.project_city,
        "area_sqm": str(lead.area_sqm),
        "description": lead.description,
        "status": lead.status,
    }


def _validate_completion_year(value):
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise ValidationError(
            detail="سال تکمیل پروژه معتبر نیست.",
            details={"completion_year": ["سال تکمیل پروژه معتبر نیست."]},
        )
    try:
        year = int(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(
            detail="سال تکمیل پروژه معتبر نیست.",
            details={"completion_year": ["سال تکمیل پروژه معتبر نیست."]},
        ) from exc
    if year < 1300 or year > 2200:
        raise ValidationError(
            detail="سال تکمیل پروژه معتبر نیست.",
            details={"completion_year": ["سال تکمیل پروژه معتبر نیست."]},
        )
    return year


# ---------------------------------------------------------------------------
# Team portfolio
# ---------------------------------------------------------------------------


def create_portfolio(*, actor, data, request=None):
    item = TeamPortfolio(
        title=_clean_text(data.get("title"), "title", 200, required=True),
        slug=_clean_text(data.get("slug"), "slug", 220, required=True),
        category_label=_clean_text(
            data.get("category_label"), "category_label", 150, required=True
        ),
        description=_clean_text(data.get("description"), "description"),
        location=_clean_text(data.get("location"), "location", 150),
        completion_year=_validate_completion_year(data.get("completion_year")),
        media_keys=_normalize_string_list(data.get("media_keys"), "media_keys"),
        is_active=bool(data.get("is_active", True)),
        sort_order=int(data.get("sort_order") or 0),
    )
    with transaction.atomic():
        try:
            item.save()
        except IntegrityError as exc:
            message = "پروژه‌ای با این نامک از قبل وجود دارد."
            raise ValidationError(detail=message, details={"slug": [message]}) from exc
        _audit(
            actor=actor,
            action="cms.portfolio.create",
            entity_type="TeamPortfolio",
            entity_id=item.id,
            before=None,
            after=_portfolio_snapshot(item),
            request=request,
        )
        return item


def update_portfolio(*, actor, item, data, request=None):
    with transaction.atomic():
        item = TeamPortfolio.objects.select_for_update().get(pk=item.pk)
        before = _portfolio_snapshot(item)
        if "title" in data:
            item.title = _clean_text(data["title"], "title", 200, required=True)
        if "slug" in data:
            item.slug = _clean_text(data["slug"], "slug", 220, required=True)
        if "category_label" in data:
            item.category_label = _clean_text(
                data["category_label"], "category_label", 150, required=True
            )
        if "description" in data:
            item.description = _clean_text(data["description"], "description")
        if "location" in data:
            item.location = _clean_text(data["location"], "location", 150)
        if "completion_year" in data:
            item.completion_year = _validate_completion_year(data["completion_year"])
        if "media_keys" in data:
            item.media_keys = _normalize_string_list(
                data["media_keys"], "media_keys"
            )
        if "is_active" in data:
            item.is_active = bool(data["is_active"])
        if "sort_order" in data:
            item.sort_order = int(data["sort_order"] or 0)
        try:
            item.save()
        except IntegrityError as exc:
            message = "پروژه‌ای با این نامک از قبل وجود دارد."
            raise ValidationError(detail=message, details={"slug": [message]}) from exc
        _audit(
            actor=actor,
            action="cms.portfolio.update",
            entity_type="TeamPortfolio",
            entity_id=item.id,
            before=before,
            after=_portfolio_snapshot(item),
            request=request,
        )
        return item


def delete_portfolio(*, actor, item, request=None):
    with transaction.atomic():
        item = TeamPortfolio.objects.select_for_update().get(pk=item.pk)
        before = _portfolio_snapshot(item)
        entity_id = item.id
        item.delete()
        _audit(
            actor=actor,
            action="cms.portfolio.delete",
            entity_type="TeamPortfolio",
            entity_id=entity_id,
            before=before,
            after=None,
            request=request,
        )


# ---------------------------------------------------------------------------
# Team services
# ---------------------------------------------------------------------------


def create_service(*, actor, data, request=None):
    item = TeamService(
        title=_clean_text(data.get("title"), "title", 200, required=True),
        slug=_clean_text(data.get("slug"), "slug", 220, required=True),
        summary=_clean_text(data.get("summary"), "summary", 500),
        description=_clean_text(data.get("description"), "description"),
        features=_normalize_string_list(
            data.get("features"), "features", max_items=50, max_length=300
        ),
        media_keys=_normalize_string_list(data.get("media_keys"), "media_keys"),
        is_active=bool(data.get("is_active", True)),
        sort_order=int(data.get("sort_order") or 0),
    )
    with transaction.atomic():
        try:
            item.save()
        except IntegrityError as exc:
            message = "خدمتی با این نامک از قبل وجود دارد."
            raise ValidationError(detail=message, details={"slug": [message]}) from exc
        _audit(
            actor=actor,
            action="cms.service.create",
            entity_type="TeamService",
            entity_id=item.id,
            before=None,
            after=_service_snapshot(item),
            request=request,
        )
        return item


def update_service(*, actor, item, data, request=None):
    with transaction.atomic():
        item = TeamService.objects.select_for_update().get(pk=item.pk)
        before = _service_snapshot(item)
        if "title" in data:
            item.title = _clean_text(data["title"], "title", 200, required=True)
        if "slug" in data:
            item.slug = _clean_text(data["slug"], "slug", 220, required=True)
        if "summary" in data:
            item.summary = _clean_text(data["summary"], "summary", 500)
        if "description" in data:
            item.description = _clean_text(data["description"], "description")
        if "features" in data:
            item.features = _normalize_string_list(
                data["features"], "features", max_items=50, max_length=300
            )
        if "media_keys" in data:
            item.media_keys = _normalize_string_list(
                data["media_keys"], "media_keys"
            )
        if "is_active" in data:
            item.is_active = bool(data["is_active"])
        if "sort_order" in data:
            item.sort_order = int(data["sort_order"] or 0)
        try:
            item.save()
        except IntegrityError as exc:
            message = "خدمتی با این نامک از قبل وجود دارد."
            raise ValidationError(detail=message, details={"slug": [message]}) from exc
        _audit(
            actor=actor,
            action="cms.service.update",
            entity_type="TeamService",
            entity_id=item.id,
            before=before,
            after=_service_snapshot(item),
            request=request,
        )
        return item


def delete_service(*, actor, item, request=None):
    with transaction.atomic():
        item = TeamService.objects.select_for_update().get(pk=item.pk)
        before = _service_snapshot(item)
        entity_id = item.id
        item.delete()
        _audit(
            actor=actor,
            action="cms.service.delete",
            entity_type="TeamService",
            entity_id=entity_id,
            before=before,
            after=None,
            request=request,
        )


# ---------------------------------------------------------------------------
# Team execution leads
# ---------------------------------------------------------------------------


def _generate_tracking_code():
    while True:
        code = f"TL-{secrets.randbelow(90000) + 10000}"
        if not TeamServiceLead.objects.filter(tracking_code=code).exists():
            return code


def create_team_lead(*, user, service_type, project_city, area_sqm, description="", request=None):
    service_type = _clean_text(service_type, "service_type", 200, required=True)
    project_city = _clean_text(project_city, "project_city", 100, required=True)
    description = _clean_text(description, "description")
    try:
        area = Decimal(str(area_sqm))
    except (InvalidOperation, TypeError, ValueError) as exc:
        message = "متراژ پروژه معتبر نیست."
        raise ValidationError(detail=message, details={"area_sqm": [message]}) from exc
    if area <= 0:
        message = "متراژ پروژه باید بزرگ‌تر از صفر باشد."
        raise ValidationError(detail=message, details={"area_sqm": [message]})
    area = area.quantize(Decimal("0.01"))
    return TeamServiceLead.objects.create(
        user=user,
        tracking_code=_generate_tracking_code(),
        service_type=service_type,
        project_city=project_city,
        area_sqm=area,
        description=description,
        status=TeamServiceLead.Status.NEW,
    )


def update_team_lead_status(*, actor, lead, status, request=None):
    target = str(status or "").strip().upper()
    if target not in TeamServiceLead.Status.values:
        message = "وضعیت سرنخ باید NEW، CONTACTED یا ARCHIVED باشد."
        raise ValidationError(detail=message, details={"status": [message]})
    with transaction.atomic():
        lead = TeamServiceLead.objects.select_for_update().get(pk=lead.pk)
        if lead.status == target:
            return lead
        before = _lead_snapshot(lead)
        lead.status = target
        lead.save(update_fields=["status", "updated_at"])
        _audit(
            actor=actor,
            action="cms.lead.update_status",
            entity_type="TeamServiceLead",
            entity_id=lead.id,
            before=before,
            after=_lead_snapshot(lead),
            request=request,
        )
        return lead
