from apps.specialists.models import (
    ProjectRequest,
    Specialist,
    SpecialistCategory,
    SpecialistPortfolioItem,
)


def make_specialist_category(name, slug, *, parent=None, sort_order=0):
    return SpecialistCategory.objects.create(
        name=name, slug=slug, parent=parent, sort_order=sort_order
    )


def make_specialist(
    full_name,
    slug,
    *,
    specialist_type="ENGINEER",
    categories=None,
    operating_cities=None,
    bio="",
    specialty_tags=None,
    experience_years=5,
    resume_summary="",
    avatar_key=None,
    internal_phone="+989121234567",
    is_active=True,
):
    specialist = Specialist.objects.create(
        full_name=full_name,
        slug=slug,
        specialist_type=specialist_type,
        operating_cities=operating_cities if operating_cities is not None else ["تهران"],
        bio=bio,
        specialty_tags=specialty_tags or [],
        experience_years=experience_years,
        resume_summary=resume_summary,
        avatar_key=avatar_key,
        internal_phone=internal_phone,
        is_active=is_active,
    )
    if categories:
        specialist.categories.set(categories)
    return specialist


def add_portfolio(specialist, title="پروژه نمونه", media_keys=None, city="تهران"):
    return SpecialistPortfolioItem.objects.create(
        specialist=specialist,
        title=title,
        description="توضیح نمونه‌کار",
        city=city,
        media_keys=media_keys or ["public/specialists/sample-1.jpg"],
    )


def project_payload(specialist=None, **overrides):
    data = {
        "project_city": "تهران",
        "property_type": "ساختمان مسکونی",
        "area_sqm": "120.50",
        "operation_type": "اجرای نما",
        "description": "نیاز به اجرای نمای سنگ",
        "attachments": [],
    }
    if specialist is not None:
        data["specialist_id"] = str(specialist.id)
    data.update(overrides)
    return data


def create_request_via_api(client, specialist, **overrides):
    response = client.post(
        "/api/v1/specialists/requests/",
        project_payload(specialist, **overrides),
        format="json",
    )
    assert response.status_code == 201, response.content
    return response.json()


def all_key_names(payload):
    keys = set()
    if isinstance(payload, dict):
        for key, value in payload.items():
            keys.add(key)
            keys.update(all_key_names(value))
    elif isinstance(payload, list):
        for item in payload:
            keys.update(all_key_names(item))
    return keys
