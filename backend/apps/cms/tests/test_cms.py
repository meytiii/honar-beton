import pytest
from rest_framework.test import APIClient

from apps.accounts.models import AuditLog
from apps.catalog.tests.helpers import client_for
from apps.cms.models import TeamPortfolio, TeamService, TeamServiceLead

pytestmark = pytest.mark.django_db


def test_admin_cms_portfolio_crud_public_reads_rbac_and_audit(
    customer_client,
    manager_client,
    admin_client,
    operator_client,
    content_manager,
    super_admin,
):
    admin_url = "/api/v1/admin/cms/portfolio/"
    public_url = "/api/v1/team/portfolio/"
    payload = {
        "title": "برج مسکونی نیاوران",
        "slug": "nayavaran-tower",
        "category_label": "ساختمان مسکونی",
        "description": "اجرای کامل نما و سازه",
        "location": "تهران",
        "completion_year": 1402,
        "media_keys": ["public/team/nayavaran-1.jpg", "public/team/nayavaran-2.jpg"],
        "sort_order": 2,
    }
    assert APIClient().post(admin_url, payload, format="json").status_code == 401
    assert customer_client.post(admin_url, payload, format="json").status_code == 403
    assert operator_client.post(admin_url, payload, format="json").status_code == 403
    assert operator_client.get(admin_url).status_code == 403

    created = manager_client.post(admin_url, payload, format="json")
    assert created.status_code == 201, created.content
    body = created.json()
    item_id = body["id"]
    assert body["title"] == "برج مسکونی نیاوران"
    assert body["slug"] == "nayavaran-tower"
    assert body["completion_year"] == 1402
    assert body["media_keys"] == [
        "public/team/nayavaran-1.jpg",
        "public/team/nayavaran-2.jpg",
    ]
    assert body["is_active"] is True
    log = AuditLog.objects.get(action="cms.portfolio.create")
    assert log.actor == content_manager
    assert log.entity_type == "TeamPortfolio"
    assert str(log.entity_id) == item_id
    assert log.changes["before"] is None
    assert log.changes["after"]["slug"] == "nayavaran-tower"

    duplicate = manager_client.post(admin_url, payload, format="json")
    assert duplicate.status_code == 400
    assert duplicate.json()["error"]["code"] == "VALIDATION_ERROR"
    bad_year = manager_client.post(
        admin_url,
        {**payload, "slug": "bad-year", "completion_year": 100},
        format="json",
    )
    assert bad_year.status_code == 400
    assert bad_year.json()["error"]["code"] == "VALIDATION_ERROR"

    second = manager_client.post(
        admin_url,
        {
            "title": "ویلای لواسان",
            "slug": "lavasan-villa",
            "category_label": "ویلا",
            "location": "لواسان",
            "completion_year": 1401,
            "sort_order": 1,
        },
        format="json",
    )
    assert second.status_code == 201
    archived = manager_client.post(
        admin_url,
        {
            "title": "پروژه بایگانی",
            "slug": "archived-project",
            "category_label": "ویلا",
            "location": "تهران",
            "is_active": False,
        },
        format="json",
    )
    assert archived.status_code == 201
    archived_id = archived.json()["id"]
    assert archived.json()["is_active"] is False

    listing = APIClient().get(public_url)
    assert listing.status_code == 200
    listing_body = listing.json()
    assert isinstance(listing_body, list)
    assert [item["slug"] for item in listing_body] == [
        "lavasan-villa",
        "nayavaran-tower",
    ]
    assert "is_active" not in listing_body[0]
    assert listing_body[1]["media_keys"] == payload["media_keys"]

    by_category = APIClient().get(public_url, {"category": "ویلا"}).json()
    assert [item["slug"] for item in by_category] == ["lavasan-villa"]
    by_location = APIClient().get(public_url, {"location": "تهران"}).json()
    assert [item["slug"] for item in by_location] == ["nayavaran-tower"]
    by_year = APIClient().get(public_url, {"year": "1402"}).json()
    assert [item["slug"] for item in by_year] == ["nayavaran-tower"]
    assert APIClient().get(public_url, {"year": "abc"}).status_code == 400
    by_search = APIClient().get(public_url, {"search": "نیاوران"}).json()
    assert [item["slug"] for item in by_search] == ["nayavaran-tower"]

    detail = APIClient().get(f"{public_url}nayavaran-tower/")
    assert detail.status_code == 200
    assert detail.json()["media_keys"] == payload["media_keys"]
    assert APIClient().get(f"{public_url}archived-project/").status_code == 404
    assert APIClient().get(f"{public_url}missing/").status_code == 404

    admin_list = manager_client.get(admin_url)
    assert admin_list.status_code == 200
    assert len(admin_list.json()) == 3
    admin_by_category = admin_client.get(admin_url, {"category": "ویلا"}).json()
    assert len(admin_by_category) == 2
    assert manager_client.get(f"{admin_url}{item_id}/").status_code == 200
    assert admin_client.get(admin_url).status_code == 200
    super_create = client_for(super_admin).post(
        admin_url,
        {
            "title": "پروژه ویژه",
            "slug": "special-project",
            "category_label": "تجاری",
        },
        format="json",
    )
    assert super_create.status_code == 201

    patched = admin_client.patch(
        f"{admin_url}{item_id}/",
        {"title": "برج نیاوران (ویرایش‌شده)", "location": "تهران - نیاوران"},
        format="json",
    )
    assert patched.status_code == 200
    assert patched.json()["title"] == "برج نیاوران (ویرایش‌شده)"
    update_log = AuditLog.objects.get(action="cms.portfolio.update")
    assert update_log.changes["before"]["title"] == "برج مسکونی نیاوران"
    assert update_log.changes["after"]["location"] == "تهران - نیاوران"
    assert (
        manager_client.patch(
            "/api/v1/admin/cms/portfolio/00000000-0000-0000-0000-000000000000/",
            {"title": "x"},
            format="json",
        ).status_code
        == 404
    )

    deleted = manager_client.delete(f"{admin_url}{archived_id}/")
    assert deleted.status_code == 204
    delete_log = AuditLog.objects.get(action="cms.portfolio.delete")
    assert delete_log.changes["before"]["slug"] == "archived-project"
    assert delete_log.changes["after"] is None
    assert not TeamPortfolio.objects.filter(pk=archived_id).exists()
    assert (
        manager_client.delete(f"{admin_url}{archived_id}/").status_code == 404
    )


def test_admin_cms_services_crud_rbac_audit_and_public(
    customer_client,
    manager_client,
    admin_client,
    operator_client,
    content_manager,
    super_admin,
):
    admin_url = "/api/v1/admin/cms/services/"
    public_url = "/api/v1/team/services/"
    payload = {
        "title": "اجرای نما",
        "slug": "facade-execution",
        "summary": "طراحی و اجرای نمای ساختمان",
        "description": "اجرای صفر تا صد نما با تیم تخصصی",
        "features": ["طراحی نما", "اجرای نما", "نظارت"],
        "media_keys": ["public/team/service-facade.jpg"],
        "sort_order": 1,
    }
    assert APIClient().post(admin_url, payload, format="json").status_code == 401
    assert customer_client.post(admin_url, payload, format="json").status_code == 403
    assert operator_client.get(admin_url).status_code == 403

    created = manager_client.post(admin_url, payload, format="json")
    assert created.status_code == 201, created.content
    body = created.json()
    item_id = body["id"]
    assert body["features"] == payload["features"]
    assert body["media_keys"] == payload["media_keys"]
    log = AuditLog.objects.get(action="cms.service.create")
    assert log.actor == content_manager
    assert log.entity_type == "TeamService"
    assert str(log.entity_id) == item_id

    assert (
        manager_client.post(admin_url, payload, format="json").status_code == 400
    )
    bad_features = manager_client.post(
        admin_url,
        {**payload, "slug": "bad-features", "features": "not-a-list"},
        format="json",
    )
    assert bad_features.status_code == 400
    assert bad_features.json()["error"]["code"] == "VALIDATION_ERROR"

    inactive = manager_client.post(
        admin_url,
        {
            "title": "خدمت غیرفعال",
            "slug": "inactive-service",
            "summary": "غیرفعال",
            "is_active": False,
        },
        format="json",
    )
    assert inactive.status_code == 201
    inactive_id = inactive.json()["id"]

    listing = APIClient().get(public_url)
    assert listing.status_code == 200
    listing_body = listing.json()
    assert isinstance(listing_body, list)
    assert [item["slug"] for item in listing_body] == ["facade-execution"]
    assert listing_body[0]["features"] == payload["features"]
    detail = APIClient().get(f"{public_url}facade-execution/")
    assert detail.status_code == 200
    assert detail.json()["media_keys"] == payload["media_keys"]
    assert APIClient().get(f"{public_url}inactive-service/").status_code == 404
    assert APIClient().get(f"{public_url}missing/").status_code == 404

    assert admin_client.get(admin_url).status_code == 200
    assert client_for(super_admin).get(admin_url).status_code == 200
    assert len(admin_client.get(admin_url).json()) == 2
    patched = client_for(super_admin).patch(
        f"{admin_url}{item_id}/",
        {"summary": "خلاصه ویرایش‌شده", "features": ["طراحی", "اجرا"]},
        format="json",
    )
    assert patched.status_code == 200
    assert patched.json()["summary"] == "خلاصه ویرایش‌شده"
    assert patched.json()["features"] == ["طراحی", "اجرا"]
    update_log = AuditLog.objects.get(action="cms.service.update")
    assert update_log.actor == super_admin
    assert update_log.changes["after"]["features"] == ["طراحی", "اجرا"]
    assert (
        manager_client.get(
            "/api/v1/admin/cms/services/00000000-0000-0000-0000-000000000000/"
        ).status_code
        == 404
    )
    assert manager_client.delete(f"{admin_url}{inactive_id}/").status_code == 204
    delete_log = AuditLog.objects.get(action="cms.service.delete")
    assert delete_log.changes["after"] is None
    assert not TeamService.objects.filter(pk=inactive_id).exists()


def test_team_lead_form_and_admin_status_management(
    customer,
    customer_client,
    other_client,
    manager_client,
    admin_client,
    operator_client,
    content_manager,
    super_admin,
):
    lead_url = "/api/v1/team/leads/"
    admin_url = "/api/v1/admin/cms/leads/"
    payload = {
        "service_type": "اجرای صفر تا صد",
        "project_city": "تهران",
        "area_sqm": "185.50",
        "description": "پروژه مسکونی چهار طبقه",
    }
    assert APIClient().post(lead_url, payload, format="json").status_code == 401
    created = customer_client.post(lead_url, payload, format="json")
    assert created.status_code == 201, created.content
    body = created.json()
    lead_id = body["id"]
    assert body["tracking_code"].startswith("TL-")
    assert len(body["tracking_code"]) == 8
    assert body["service_type"] == "اجرای صفر تا صد"
    assert body["project_city"] == "تهران"
    assert body["area_sqm"] == "185.50"
    assert body["status"] == "NEW"
    assert "user" not in body
    lead = TeamServiceLead.objects.get(pk=lead_id)
    assert lead.user_id == customer.id
    assert lead.tracking_code == body["tracking_code"]

    for bad_payload in (
        {**payload, "service_type": ""},
        {**payload, "project_city": ""},
        {**payload, "area_sqm": "0"},
        {**payload, "area_sqm": "-5"},
        {k: v for k, v in payload.items() if k != "service_type"},
    ):
        response = customer_client.post(lead_url, bad_payload, format="json")
        assert response.status_code == 400, bad_payload
        assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert TeamServiceLead.objects.count() == 1

    other = other_client.post(
        lead_url,
        {
            "service_type": "اجرای نما",
            "project_city": "کرج",
            "area_sqm": "90",
            "description": "نمای ساختمان اداری",
        },
        format="json",
    )
    assert other.status_code == 201
    other_body = other.json()
    assert other_body["tracking_code"].startswith("TL-")
    assert other_body["tracking_code"] != body["tracking_code"]

    assert APIClient().get(admin_url).status_code == 401
    assert customer_client.get(admin_url).status_code == 403
    assert operator_client.get(admin_url).status_code == 403
    listing = manager_client.get(admin_url)
    assert listing.status_code == 200
    listing_body = listing.json()
    assert len(listing_body) == 2
    first_row = next(item for item in listing_body if item["id"] == lead_id)
    assert first_row["user"]["phone_number"] == customer.phone_number
    assert first_row["tracking_code"] == body["tracking_code"]
    assert "full_name" in first_row["user"]
    assert admin_client.get(admin_url).status_code == 200
    assert client_for(super_admin).get(admin_url).status_code == 200

    new_only = manager_client.get(admin_url, {"status": "NEW"}).json()
    assert len(new_only) == 2
    assert manager_client.get(admin_url, {"status": "CONTACTED"}).json() == []
    assert manager_client.get(admin_url, {"status": "BAD"}).status_code == 400
    by_city = manager_client.get(admin_url, {"search": "کرج"}).json()
    assert len(by_city) == 1
    by_phone = manager_client.get(
        admin_url, {"search": customer.phone_number}
    ).json()
    assert [item["id"] for item in by_phone] == [lead_id]
    assert manager_client.get(f"{admin_url}{lead_id}/").status_code == 200
    lead_detail = manager_client.get(f"{admin_url}{lead_id}/").json()
    assert lead_detail["tracking_code"] == body["tracking_code"]
    assert (
        manager_client.get(
            f"{admin_url}00000000-0000-0000-0000-000000000000/"
        ).status_code
        == 404
    )

    detail_url = f"{admin_url}{lead_id}/"
    assert (
        APIClient().patch(detail_url, {"status": "CONTACTED"}, format="json").status_code
        == 401
    )
    assert (
        customer_client.patch(
            detail_url, {"status": "CONTACTED"}, format="json"
        ).status_code
        == 403
    )
    assert (
        operator_client.patch(
            detail_url, {"status": "CONTACTED"}, format="json"
        ).status_code
        == 403
    )
    contacted = manager_client.patch(
        detail_url, {"status": "CONTACTED"}, format="json"
    )
    assert contacted.status_code == 200, contacted.content
    assert contacted.json()["status"] == "CONTACTED"
    assert contacted.json()["user"]["phone_number"] == customer.phone_number
    log = AuditLog.objects.get(action="cms.lead.update_status")
    assert log.actor == content_manager
    assert log.entity_type == "TeamServiceLead"
    assert str(log.entity_id) == lead_id
    assert log.changes["before"]["status"] == "NEW"
    assert log.changes["after"]["status"] == "CONTACTED"

    same = manager_client.patch(detail_url, {"status": "CONTACTED"}, format="json")
    assert same.status_code == 200
    assert AuditLog.objects.filter(action="cms.lead.update_status").count() == 1

    invalid = manager_client.patch(detail_url, {"status": "DONE"}, format="json")
    assert invalid.status_code == 400
    assert invalid.json()["error"]["code"] == "VALIDATION_ERROR"
    assert (
        manager_client.patch(
            f"{admin_url}00000000-0000-0000-0000-000000000000/",
            {"status": "ARCHIVED"},
            format="json",
        ).status_code
        == 404
    )

    archived = client_for(super_admin).patch(
        detail_url, {"status": "ARCHIVED"}, format="json"
    )
    assert archived.status_code == 200
    assert archived.json()["status"] == "ARCHIVED"
    assert AuditLog.objects.filter(action="cms.lead.update_status").count() == 2
    archived_list = manager_client.get(admin_url, {"status": "ARCHIVED"}).json()
    assert [item["id"] for item in archived_list] == [lead_id]
    contacted_list = manager_client.get(admin_url, {"status": "CONTACTED"}).json()
    assert contacted_list == []
