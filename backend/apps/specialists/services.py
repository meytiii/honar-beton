import secrets
import uuid
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.utils import timezone

from apps.accounts.services import get_client_ip, record_audit_log
from apps.core import storage
from apps.core.exceptions import (
    ConflictError,
    InvalidStateTransition,
    NotFoundError,
    RateLimitExceeded,
    StorageServiceUnavailable,
    ValidationError,
)
from apps.core.system_settings import get_effective_max_active_requests
from apps.notifications.services import dispatch_user_notification

from .models import (
    ProjectRequest,
    Specialist,
    SpecialistCategory,
    SpecialistPortfolioItem,
    SpecialistProposal,
)

SPECIALIST_CATEGORY_NOT_DELETABLE = (
    "این دسته‌بندی دارای زیرمجموعه یا متخصص است و قابل حذف نیست."
)
SPECIALIST_NOT_DELETABLE = "این متخصص دارای درخواست پروژه است و قابل حذف نیست."
DUPLICATE_OPEN_REQUEST_MESSAGE = (
    "شما در حال حاضر یک درخواست باز برای این متخصص دارید"
)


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


def normalize_string_list(value, field, *, max_items=50, max_length=200):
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


# ---------------------------------------------------------------------------
# Snapshots
# ---------------------------------------------------------------------------


def _category_snapshot(category):
    return {
        "id": str(category.id),
        "parent": str(category.parent_id) if category.parent_id else None,
        "name": category.name,
        "slug": category.slug,
        "path": category.path,
        "sort_order": category.sort_order,
    }


def _portfolio_snapshot(item):
    return {
        "id": str(item.id),
        "specialist": str(item.specialist_id),
        "title": item.title,
        "description": item.description,
        "city": item.city,
        "media_keys": list(item.media_keys or []),
    }


def _specialist_snapshot(specialist):
    return {
        "id": str(specialist.id),
        "full_name": specialist.full_name,
        "slug": specialist.slug,
        "specialist_type": specialist.specialist_type,
        "categories": sorted(
            str(category_id)
            for category_id in specialist.categories.values_list("id", flat=True)
        ),
        "operating_cities": list(specialist.operating_cities or []),
        "bio": specialist.bio,
        "specialty_tags": list(specialist.specialty_tags or []),
        "experience_years": specialist.experience_years,
        "resume_summary": specialist.resume_summary,
        "avatar_key": specialist.avatar_key,
        "internal_phone": specialist.internal_phone,
        "is_active": specialist.is_active,
        "portfolio_items": [
            _portfolio_snapshot(item)
            for item in specialist.portfolio_items.all().order_by("created_at", "id")
        ],
    }


def _request_snapshot(project_request):
    return {
        "id": str(project_request.id),
        "tracking_code": project_request.tracking_code,
        "employer": str(project_request.employer_id),
        "specialist": str(project_request.specialist_id),
        "project_city": project_request.project_city,
        "property_type": project_request.property_type,
        "area_sqm": str(project_request.area_sqm),
        "operation_type": project_request.operation_type,
        "description": project_request.description,
        "attachments": list(project_request.attachments or []),
        "status": project_request.status,
    }


def _proposal_snapshot(proposal):
    if proposal is None:
        return None
    return {
        "id": str(proposal.id),
        "project_request": str(proposal.project_request_id),
        "proposed_price": int(proposal.proposed_price),
        "estimated_duration": proposal.estimated_duration,
        "execution_terms": proposal.execution_terms,
        "admin_notes": proposal.admin_notes,
        "submitted_by": str(proposal.submitted_by_id),
    }


# ---------------------------------------------------------------------------
# Specialist categories
# ---------------------------------------------------------------------------


def create_specialist_category(*, actor, name, slug=None, parent=None, sort_order=0, request=None):
    name = _clean_text(name, "name", 150, required=True)
    slug_text = _clean_text(slug, "slug", 180) or name
    with transaction.atomic():
        if parent is not None:
            parent = SpecialistCategory.objects.select_for_update().get(pk=parent.pk)
        try:
            category = SpecialistCategory.objects.create(
                parent=parent,
                name=name,
                slug=slug_text,
                sort_order=int(sort_order or 0),
            )
        except IntegrityError as exc:
            message = "دسته‌بندی متخصصی با این نامک از قبل وجود دارد."
            raise ValidationError(detail=message, details={"slug": [message]}) from exc
        _audit(
            actor=actor,
            action="specialist_category.create",
            entity_type="SpecialistCategory",
            entity_id=category.id,
            before=None,
            after=_category_snapshot(category),
            request=request,
        )
        return category


def update_specialist_category(*, actor, category, data, request=None):
    with transaction.atomic():
        category = SpecialistCategory.objects.select_for_update().get(
            pk=category.pk
        )
        before = _category_snapshot(category)
        old_path = category.path
        new_parent = category.parent
        if "parent" in data:
            new_parent = data["parent"]
            if new_parent is not None:
                new_parent = SpecialistCategory.objects.get(pk=new_parent.pk)
                if new_parent.pk == category.pk or new_parent.path.startswith(old_path):
                    message = "انتقال دسته‌بندی زیر شاخه خود آن مجاز نیست."
                    raise ValidationError(
                        detail=message, details={"parent": [message]}
                    )
        if "name" in data:
            category.name = _clean_text(data["name"], "name", 150, required=True)
        if "slug" in data:
            category.slug = _clean_text(data["slug"], "slug", 180, required=True)
        if "sort_order" in data:
            category.sort_order = int(data["sort_order"] or 0)
        category.parent = new_parent
        new_path = f"{new_parent.path if new_parent else '/'}{category.id}/"
        category.path = new_path
        try:
            category.save()
        except IntegrityError as exc:
            message = "دسته‌بندی متخصصی با این نامک از قبل وجود دارد."
            raise ValidationError(detail=message, details={"slug": [message]}) from exc
        if new_path != old_path:
            descendants = SpecialistCategory.objects.select_for_update().filter(
                path__startswith=old_path
            ).exclude(pk=category.pk)
            for descendant in descendants:
                descendant.path = new_path + descendant.path[len(old_path):]
                descendant.save(update_fields=["path", "updated_at"])
        _audit(
            actor=actor,
            action="specialist_category.update",
            entity_type="SpecialistCategory",
            entity_id=category.id,
            before=before,
            after=_category_snapshot(category),
            request=request,
        )
        return category


def delete_specialist_category(*, actor, category, request=None):
    with transaction.atomic():
        category = SpecialistCategory.objects.select_for_update().get(pk=category.pk)
        if category.children.exists() or category.specialists.exists():
            raise ConflictError(detail=SPECIALIST_CATEGORY_NOT_DELETABLE)
        before = _category_snapshot(category)
        entity_id = category.id
        try:
            category.delete()
        except ProtectedError as exc:
            raise ConflictError(detail=SPECIALIST_CATEGORY_NOT_DELETABLE) from exc
        _audit(
            actor=actor,
            action="specialist_category.delete",
            entity_type="SpecialistCategory",
            entity_id=entity_id,
            before=before,
            after=None,
            request=request,
        )


# ---------------------------------------------------------------------------
# Specialists & portfolio
# ---------------------------------------------------------------------------


def _validate_internal_phone(value):
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    if len(text) > 15:
        message = "شماره تماس داخلی نباید بیشتر از ۱۵ کاراکتر باشد."
        raise ValidationError(detail=message, details={"internal_phone": [message]})
    return text


def _apply_specialist_fields(specialist, data):
    if "full_name" in data:
        specialist.full_name = _clean_text(
            data["full_name"], "full_name", 150, required=True
        )
    if "slug" in data:
        specialist.slug = _clean_text(data["slug"], "slug", 180, required=True)
    if "specialist_type" in data:
        value = str(data["specialist_type"]).strip().upper()
        if value not in Specialist.SpecialistType.values:
            message = "نوع متخصص باید ENGINEER یا CONTRACTOR باشد."
            raise ValidationError(
                detail=message, details={"specialist_type": [message]}
            )
        specialist.specialist_type = value
    if "operating_cities" in data:
        specialist.operating_cities = normalize_string_list(
            data["operating_cities"], "operating_cities", max_items=100, max_length=100
        )
    if "bio" in data:
        specialist.bio = _clean_text(data["bio"], "bio")
    if "specialty_tags" in data:
        specialist.specialty_tags = normalize_string_list(
            data["specialty_tags"], "specialty_tags", max_items=30, max_length=100
        )
    if "experience_years" in data:
        try:
            years = int(data["experience_years"])
        except (TypeError, ValueError) as exc:
            message = "سابقه کار باید عدد صحیح غیرمنفی باشد."
            raise ValidationError(
                detail=message, details={"experience_years": [message]}
            ) from exc
        if years < 0:
            message = "سابقه کار باید عدد صحیح غیرمنفی باشد."
            raise ValidationError(
                detail=message, details={"experience_years": [message]}
            )
        specialist.experience_years = years
    if "resume_summary" in data:
        specialist.resume_summary = _clean_text(data["resume_summary"], "resume_summary")
    if "avatar_key" in data:
        specialist.avatar_key = _clean_text(data["avatar_key"], "avatar_key", 500) or None
    if "internal_phone" in data:
        specialist.internal_phone = _validate_internal_phone(data["internal_phone"])
    if "is_active" in data:
        specialist.is_active = bool(data["is_active"])
    return specialist


def create_specialist(*, actor, data, request=None):
    categories = data.get("categories")
    with transaction.atomic():
        specialist = Specialist(
            full_name=data.get("full_name", ""),
            slug=data.get("slug", ""),
            specialist_type=data.get("specialist_type", ""),
        )
        _apply_specialist_fields(specialist, data)
        try:
            specialist.save()
        except IntegrityError as exc:
            message = "متخصصی با این نامک از قبل وجود دارد."
            raise ValidationError(detail=message, details={"slug": [message]}) from exc
        if categories is not None:
            specialist.categories.set(categories)
        _audit(
            actor=actor,
            action="specialist.create",
            entity_type="Specialist",
            entity_id=specialist.id,
            before=None,
            after=_specialist_snapshot(specialist),
            request=request,
        )
        return specialist


def update_specialist(*, actor, specialist, data, request=None):
    with transaction.atomic():
        specialist = Specialist.objects.select_for_update().get(pk=specialist.pk)
        before = _specialist_snapshot(specialist)
        if "specialist_type" in data:
            # Validate before mutating required fields.
            value = str(data["specialist_type"]).strip().upper()
            if value not in Specialist.SpecialistType.values:
                message = "نوع متخصص باید ENGINEER یا CONTRACTOR باشد."
                raise ValidationError(
                    detail=message, details={"specialist_type": [message]}
                )
        _apply_specialist_fields(specialist, data)
        try:
            specialist.save()
        except IntegrityError as exc:
            message = "متخصصی با این نامک از قبل وجود دارد."
            raise ValidationError(detail=message, details={"slug": [message]}) from exc
        if "categories" in data:
            specialist.categories.set(data["categories"] or [])
        _audit(
            actor=actor,
            action="specialist.update",
            entity_type="Specialist",
            entity_id=specialist.id,
            before=before,
            after=_specialist_snapshot(specialist),
            request=request,
        )
        return specialist


def delete_specialist(*, actor, specialist, request=None):
    with transaction.atomic():
        specialist = Specialist.objects.select_for_update().get(pk=specialist.pk)
        if specialist.project_requests.exists():
            raise ConflictError(detail=SPECIALIST_NOT_DELETABLE)
        before = _specialist_snapshot(specialist)
        entity_id = specialist.id
        specialist.delete()
        _audit(
            actor=actor,
            action="specialist.delete",
            entity_type="Specialist",
            entity_id=entity_id,
            before=before,
            after=None,
            request=request,
        )


def _apply_portfolio_fields(item, data):
    if "title" in data:
        item.title = _clean_text(data["title"], "title", 200, required=True)
    if "description" in data:
        item.description = _clean_text(data["description"], "description")
    if "city" in data:
        item.city = _clean_text(data["city"], "city", 100)
    if "media_keys" in data:
        item.media_keys = normalize_string_list(
            data["media_keys"], "media_keys", max_items=30, max_length=500
        )
    return item


def create_portfolio_item(*, actor, specialist, data, request=None):
    with transaction.atomic():
        specialist = Specialist.objects.get(pk=specialist.pk)
        item = SpecialistPortfolioItem(specialist=specialist, title="")
        _apply_portfolio_fields(item, data)
        item.save()
        _audit(
            actor=actor,
            action="specialist_portfolio.create",
            entity_type="SpecialistPortfolioItem",
            entity_id=item.id,
            before=None,
            after=_portfolio_snapshot(item),
            request=request,
        )
        return item


def update_portfolio_item(*, actor, specialist, item, data, request=None):
    with transaction.atomic():
        item = (
            SpecialistPortfolioItem.objects.select_for_update()
            .filter(pk=item.pk, specialist_id=specialist.pk)
            .first()
        )
        if item is None:
            raise NotFoundError(detail="نمونه‌کار مورد نظر یافت نشد.")
        before = _portfolio_snapshot(item)
        _apply_portfolio_fields(item, data)
        item.save()
        _audit(
            actor=actor,
            action="specialist_portfolio.update",
            entity_type="SpecialistPortfolioItem",
            entity_id=item.id,
            before=before,
            after=_portfolio_snapshot(item),
            request=request,
        )
        return item


def delete_portfolio_item(*, actor, specialist, item, request=None):
    with transaction.atomic():
        item = (
            SpecialistPortfolioItem.objects.select_for_update()
            .filter(pk=item.pk, specialist_id=specialist.pk)
            .first()
        )
        if item is None:
            raise NotFoundError(detail="نمونه‌کار مورد نظر یافت نشد.")
        before = _portfolio_snapshot(item)
        entity_id = item.id
        item.delete()
        _audit(
            actor=actor,
            action="specialist_portfolio.delete",
            entity_type="SpecialistPortfolioItem",
            entity_id=entity_id,
            before=before,
            after=None,
            request=request,
        )


# ---------------------------------------------------------------------------
# Project requests (client)
# ---------------------------------------------------------------------------


def _generate_tracking_code():
    while True:
        code = f"PR-{secrets.randbelow(90000) + 10000}"
        if not ProjectRequest.objects.filter(tracking_code=code).exists():
            return code


def _validate_attachments(user, attachments):
    keys = normalize_string_list(
        attachments, "attachments", max_items=10, max_length=500
    )
    prefix = f"specialist-requests/{user.id}/"
    for key in keys:
        if not key.startswith(prefix):
            message = "فایل پیوست باید ابتدا از طریق بخش بارگذاری پیوست ثبت شود."
            raise ValidationError(detail=message, details={"attachments": [message]})
    return keys


def store_project_attachment(*, user, uploaded_file):
    if uploaded_file is None:
        message = "فایل پیوست الزامی است."
        raise ValidationError(detail=message, details={"file": [message]})
    content = uploaded_file.read()
    max_size = int(getattr(settings, "SPECIALIST_ATTACHMENT_MAX_SIZE", 5 * 1024 * 1024))
    if len(content) > max_size:
        message = "حجم فایل پیوست بیش از حد مجاز است."
        raise ValidationError(detail=message, details={"file": [message]})
    filename = Path(getattr(uploaded_file, "name", "attachment")).name or "attachment"
    content_type = getattr(uploaded_file, "content_type", None) or "application/octet-stream"
    key = f"specialist-requests/{user.id}/{uuid.uuid4().hex}_{filename}"
    try:
        storage.upload_private_file(key, content, content_type=content_type)
    except Exception as exc:
        raise StorageServiceUnavailable() from exc
    return key


def submit_project_requests(
    *,
    user,
    specialists,
    project_city,
    property_type,
    area_sqm,
    operation_type,
    description="",
    attachments=None,
    request=None,
):
    specialists = list(specialists or [])
    if not specialists:
        message = "حداقل یک متخصص باید انتخاب شود."
        raise ValidationError(detail=message, details={"specialists": [message]})
    unique_ids = {specialist.id for specialist in specialists}
    if len(unique_ids) != len(specialists):
        message = "انتخاب تکراری متخصص مجاز نیست."
        raise ValidationError(detail=message, details={"specialists": [message]})
    project_city = _clean_text(project_city, "project_city", 100, required=True)
    property_type = _clean_text(property_type, "property_type", 100, required=True)
    operation_type = _clean_text(operation_type, "operation_type", 200, required=True)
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
    attachment_keys = _validate_attachments(user, attachments)
    for specialist in specialists:
        if not specialist.is_active:
            message = "متخصص انتخاب‌شده در حال حاضر فعال نیست."
            raise ValidationError(
                detail=message, details={"specialists": [message]}
            )

    with transaction.atomic():
        from apps.accounts.models import User

        User.objects.select_for_update().get(pk=user.pk)
        active_requests = ProjectRequest.objects.filter(
            employer_id=user.id,
            status__in=ProjectRequest.ACTIVE_STATUSES,
        )
        existing_total = active_requests.count()
        cap = get_effective_max_active_requests()
        if existing_total + len(specialists) > cap:
            raise RateLimitExceeded(
                detail=(
                    f"حداکثر تعداد درخواست‌های فعال مجاز ({cap} درخواست) تکمیل شده است."
                ),
                details={"limit": cap, "active_count": existing_total},
            )
        for specialist in specialists:
            if active_requests.filter(specialist_id=specialist.id).exists():
                raise ConflictError(
                    detail=DUPLICATE_OPEN_REQUEST_MESSAGE,
                    details={"specialist_id": str(specialist.id)},
                )
        created = []
        for specialist in specialists:
            created.append(
                ProjectRequest.objects.create(
                    tracking_code=_generate_tracking_code(),
                    employer=user,
                    specialist=specialist,
                    project_city=project_city,
                    property_type=property_type,
                    area_sqm=area,
                    operation_type=operation_type,
                    description=description,
                    attachments=list(attachment_keys),
                    status=ProjectRequest.Status.SUBMITTED,
                )
            )
        return created


def build_attachment_urls(attachments):
    urls = []
    for key in attachments or []:
        try:
            url = storage.generate_private_url(key)
        except Exception as exc:
            raise StorageServiceUnavailable() from exc
        urls.append(
            {
                "file_key": key,
                "url": url,
                "expires_in": int(settings.S3_PRIVATE_URL_EXPIRY_SECONDS),
            }
        )
    return urls


# ---------------------------------------------------------------------------
# Admin proposal workflow & client decision
# ---------------------------------------------------------------------------


def submit_proposal(
    *,
    actor,
    project_request,
    proposed_price,
    estimated_duration,
    execution_terms="",
    admin_notes="",
    request=None,
):
    if isinstance(proposed_price, bool):
        proposed_price = None
    try:
        price = int(proposed_price)
        if Decimal(str(proposed_price)) != Decimal(price):
            raise ValueError
    except (TypeError, ValueError) as exc:
        message = "مبلغ پیشنهادی باید عدد صحیح مثبت به تومان باشد."
        raise ValidationError(
            detail=message, details={"proposed_price": [message]}
        ) from exc
    if price <= 0:
        message = "مبلغ پیشنهادی باید بزرگ‌تر از صفر باشد."
        raise ValidationError(
            detail=message, details={"proposed_price": [message]}
        )
    estimated_duration = _clean_text(
        estimated_duration, "estimated_duration", 100, required=True
    )
    execution_terms = _clean_text(execution_terms, "execution_terms")
    admin_notes = _clean_text(admin_notes, "admin_notes")

    notification_payload = None
    with transaction.atomic():
        project_request = ProjectRequest.objects.select_for_update().get(
            pk=project_request.pk
        )
        if project_request.status in ProjectRequest.FINAL_STATUSES:
            message = "این درخواست نهایی شده و امکان ثبت پیشنهاد جدید وجود ندارد."
            raise InvalidStateTransition(
                detail=message, details={"status": [message]}
            )
        existing = (
            SpecialistProposal.objects.select_for_update()
            .filter(project_request=project_request)
            .first()
        )
        before = {
            "request": _request_snapshot(project_request),
            "proposal": _proposal_snapshot(existing),
        }
        if existing is None:
            proposal = SpecialistProposal(
                project_request=project_request,
                submitted_by=actor,
            )
        else:
            proposal = existing
        proposal.proposed_price = price
        proposal.estimated_duration = estimated_duration
        proposal.execution_terms = execution_terms
        proposal.admin_notes = admin_notes
        proposal.submitted_by = actor
        proposal.save()
        proposal.was_created = existing is None
        project_request.status = ProjectRequest.Status.PROPOSAL_RECEIVED
        project_request.save(update_fields=["status", "updated_at"])
        after = {
            "request": _request_snapshot(project_request),
            "proposal": _proposal_snapshot(proposal),
        }
        _audit(
            actor=actor,
            action="specialist_proposal.submit",
            entity_type="SpecialistProposal",
            entity_id=proposal.id,
            before=before,
            after=after,
            request=request,
        )
        notification_payload = (
            project_request.employer_id,
            project_request.tracking_code,
            price,
            str(project_request.id),
        )

    user_id, tracking_code, price, request_id = notification_payload
    dispatch_user_notification(
        user_id,
        title="پیشنهاد متخصص ثبت شد",
        message=(
            f"برای درخواست {tracking_code} پیشنهادی با مبلغ {price:,} تومان ثبت شد. "
            "لطفاً پیشنهاد را بررسی و تصمیم‌گیری کنید."
        ),
        sms_text=(
            f"هنر بتن: برای درخواست {tracking_code} پیشنهادی با مبلغ {price:,} تومان ثبت شد."
        ),
        payload={
            "type": "specialist_proposal_submitted",
            "project_request_id": request_id,
            "tracking_code": tracking_code,
            "proposed_price": price,
        },
    )
    return proposal


def admin_update_request_status(*, actor, project_request, status, request=None):
    target = str(status or "").strip().upper()
    if target not in (
        ProjectRequest.Status.UNDER_REVIEW,
        ProjectRequest.Status.CANCELLED,
    ):
        message = "وضعیت مقصد باید UNDER_REVIEW یا CANCELLED باشد."
        raise ValidationError(detail=message, details={"status": [message]})
    with transaction.atomic():
        project_request = ProjectRequest.objects.select_for_update().get(
            pk=project_request.pk
        )
        if project_request.status in ProjectRequest.FINAL_STATUSES:
            message = "درخواست در وضعیت نهایی قرار دارد."
            raise InvalidStateTransition(
                detail=message, details={"status": [message]}
            )
        before = _request_snapshot(project_request)
        project_request.status = target
        project_request.save(update_fields=["status", "updated_at"])
        _audit(
            actor=actor,
            action="specialist_request.update_status",
            entity_type="ProjectRequest",
            entity_id=project_request.id,
            before=before,
            after=_request_snapshot(project_request),
            request=request,
        )
        return project_request


def decide_project_request(*, user, request_id, decision, request=None):
    decision_value = str(decision or "").strip().upper()
    if decision_value not in ("SELECT", "REJECT"):
        message = "تصمیم باید SELECT یا REJECT باشد."
        raise ValidationError(detail=message, details={"decision": [message]})
    notification = None
    with transaction.atomic():
        project_request = (
            ProjectRequest.objects.select_for_update()
            .filter(pk=request_id, employer=user)
            .first()
        )
        if project_request is None:
            raise NotFoundError(detail="درخواست پروژه مورد نظر یافت نشد.")
        if project_request.status != ProjectRequest.Status.PROPOSAL_RECEIVED:
            message = "تصمیم‌گیری تنها برای درخواست دارای پیشنهاد و در وضعیت بررسی پیشنهاد مجاز است."
            raise InvalidStateTransition(
                detail=message, details={"status": [message]}
            )
        has_proposal = SpecialistProposal.objects.filter(
            project_request=project_request
        ).exists()
        if not has_proposal:
            message = "پیشنهادی برای این درخواست ثبت نشده است."
            raise InvalidStateTransition(
                detail=message, details={"proposal": [message]}
            )
        target_status = (
            ProjectRequest.Status.SELECTED
            if decision_value == "SELECT"
            else ProjectRequest.Status.REJECTED_BY_EMPLOYER
        )
        project_request.status = target_status
        project_request.save(update_fields=["status", "updated_at"])
        notification = (
            user.id,
            project_request.tracking_code,
            str(project_request.id),
            decision_value,
        )
    user_id, tracking_code, request_id_text, decision_value = notification
    if decision_value == "SELECT":
        title = "انتخاب متخصص ثبت شد"
        message_text = (
            f"شما پیشنهاد متخصص برای درخواست {tracking_code} را انتخاب کردید. "
            "کارشناسان هنر بتن برای هماهنگی با شما تماس می‌گیرند."
        )
        sms_text = f"هنر بتن: پیشنهاد متخصص برای درخواست {tracking_code} انتخاب شد."
        payload_type = "specialist_selected"
    else:
        title = "پیشنهاد متخصص رد شد"
        message_text = (
            f"پیشنهاد متخصص برای درخواست {tracking_code} رد شد."
        )
        sms_text = f"هنر بتن: پیشنهاد متخصص برای درخواست {tracking_code} رد شد."
        payload_type = "specialist_rejected"
    dispatch_user_notification(
        user_id,
        title=title,
        message=message_text,
        sms_text=sms_text,
        payload={
            "type": payload_type,
            "project_request_id": request_id_text,
            "tracking_code": tracking_code,
        },
    )
    return project_request
