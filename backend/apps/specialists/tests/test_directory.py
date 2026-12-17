import pytest
from rest_framework.test import APIClient

from apps.accounts.models import AuditLog
from apps.catalog.tests.helpers import client_for
from apps.specialists.models import (
    ProjectRequest,
    Specialist,
    SpecialistCategory,
    SpecialistPortfolioItem,
)

from .helpers import (
    add_portfolio,
    all_key_names,
    create_request_via_api,
    make_specialist,
    make_specialist_category,
)

pytestmark = pytest.mark.django_db


def test_admin_specialist_categories_crud_tree_move_and_audit(
    customer,
    content_manager,
    customer_client,
    manager_client,
    admin_client,
    operator_client,
    super_admin,
):
    url = "/api/v1/admin/specialists/categories/"
    payload = {"name": "مهندسان", "slug": "engineers"}
    assert APIClient().post(url, payload, format="json").status_code == 401
    assert customer_client.post(url, payload, format="json").status_code == 403
    assert operator_client.post(url, payload, format="json").status_code == 403

    root_response = manager_client.post(url, payload, format="json")
    assert root_response.status_code == 201, root_response.content
    root = root_response.json()
    assert root["path"] == f"/{root['id']}/"
    assert root["parent"] is None
    log = AuditLog.objects.get(action="specialist_category.create")
    assert log.actor == content_manager
    assert log.entity_type == "SpecialistCategory"
    assert str(log.entity_id) == root["id"]
    assert log.changes["before"] is None
    assert log.changes["after"]["slug"] == "engineers"

    duplicate = manager_client.post(
        url, {"name": "تکراری", "slug": "engineers"}, format="json"
    )
    assert duplicate.status_code == 400
    assert duplicate.json()["error"]["code"] == "VALIDATION_ERROR"

    child_response = manager_client.post(
        url,
        {
            "name": "مهندس سازه",
            "slug": "structural",
            "parent": root["id"],
            "sort_order": 2,
        },
        format="json",
    )
    assert child_response.status_code == 201, child_response.content
    child = child_response.json()
    assert child["path"] == f"/{root['id']}/{child['id']}/"

    tree = APIClient().get("/api/v1/specialists/categories/")
    assert tree.status_code == 200
    tree_body = tree.json()
    assert len(tree_body) == 1
    assert tree_body[0]["slug"] == "engineers"
    assert tree_body[0]["children"][0]["slug"] == "structural"

    patched = admin_client.patch(
        f"{url}{child['id']}/",
        {"name": "مهندس سازه‌های بتنی", "sort_order": 5},
        format="json",
    )
    assert patched.status_code == 200
    assert patched.json()["name"] == "مهندس سازه‌های بتنی"
    assert patched.json()["path"] == child["path"]
    assert AuditLog.objects.filter(action="specialist_category.update").count() == 1

    moved = admin_client.patch(
        f"{url}{child['id']}/", {"parent": None}, format="json"
    )
    assert moved.status_code == 200
    assert moved.json()["path"] == f"/{child['id']}/"
    tree_after_move = APIClient().get("/api/v1/specialists/categories/").json()
    assert len(tree_after_move) == 2

    child2_response = manager_client.post(
        url,
        {"name": "مهندس نما", "slug": "facade", "parent": root["id"]},
        format="json",
    )
    assert child2_response.status_code == 201
    child2 = child2_response.json()
    cycle = admin_client.patch(
        f"{url}{root['id']}/", {"parent": child2["id"]}, format="json"
    )
    assert cycle.status_code == 400
    assert cycle.json()["error"]["code"] == "VALIDATION_ERROR"
    assert SpecialistCategory.objects.get(pk=root["id"]).path == root["path"]

    not_deletable = admin_client.delete(f"{url}{root['id']}/")
    assert not_deletable.status_code == 409
    assert not_deletable.json()["error"]["code"] == "CONFLICT"
    assert manager_client.delete(f"{url}{child2['id']}/").status_code == 204
    assert AuditLog.objects.filter(action="specialist_category.delete").count() == 1
    assert admin_client.delete(f"{url}{root['id']}/").status_code == 204

    super_response = client_for(super_admin).post(
        url, {"name": "پیمانکاران", "slug": "contractors"}, format="json"
    )
    assert super_response.status_code == 201
    assert admin_client.get(url).status_code == 200


def test_public_specialist_list_filters_multi_category_city_and_hides_phone():
    customer_client = None
    root_eng = make_specialist_category("مهندسان", "engineers")
    structural = make_specialist_category(
        "مهندس سازه", "structural", parent=root_eng
    )
    facade = make_specialist_category("مهندس نما", "facade", parent=root_eng)
    contractors = make_specialist_category("پیمانکاران", "contractors")

    arash = make_specialist(
        "مهندس آرش",
        "arash-structural",
        specialist_type="ENGINEER",
        categories=[structural, facade],
        operating_cities=["تهران", "کرج"],
        bio="متخصص سازه‌های بتنی",
        specialty_tags=["بتن", "نما"],
        experience_years=10,
        resume_summary="سابقه اجرای پروژه‌های مسکونی",
        avatar_key="public/specialists/arash.jpg",
        internal_phone="+989121112233",
    )
    add_portfolio(
        arash,
        title="برج مسکونی",
        media_keys=["public/specialists/arash-project.jpg"],
    )
    bahram = make_specialist(
        "پیمانکار بهرام",
        "bahram-contractor",
        specialist_type="CONTRACTOR",
        categories=[contractors],
        operating_cities=["تهران"],
        internal_phone="+989121112244",
    )
    make_specialist(
        "مهندس غیرفعال",
        "inactive-engineer",
        specialist_type="ENGINEER",
        categories=[structural],
        operating_cities=["تهران"],
        internal_phone="+989121112255",
        is_active=False,
    )

    anonymous = APIClient()
    listing = anonymous.get("/api/v1/specialists/")
    assert listing.status_code == 200
    body = listing.json()
    assert body["count"] == 2
    slugs = {item["slug"] for item in body["results"]}
    assert slugs == {"arash-structural", "bahram-contractor"}
    for item in body["results"]:
        assert "internal_phone" not in item
        assert "121112233" not in listing.content.decode("utf-8")
        assert "121112244" not in listing.content.decode("utf-8")
    arash_card = next(
        item for item in body["results"] if item["slug"] == "arash-structural"
    )
    assert {c["slug"] for c in arash_card["categories"]} == {
        "structural",
        "facade",
    }
    assert set(arash_card["operating_cities"]) == {"تهران", "کرج"}
    assert arash_card["specialty_tags"] == ["بتن", "نما"]
    assert all_key_names(body).isdisjoint({"internal_phone"})

    by_type = anonymous.get("/api/v1/specialists/", {"type": "ENGINEER"}).json()
    assert [item["slug"] for item in by_type["results"]] == ["arash-structural"]
    by_contractor = anonymous.get(
        "/api/v1/specialists/", {"type": "CONTRACTOR"}
    ).json()
    assert [item["slug"] for item in by_contractor["results"]] == [
        "bahram-contractor"
    ]
    bad_type = anonymous.get("/api/v1/specialists/", {"type": "ARCHITECT"})
    assert bad_type.status_code == 400
    assert bad_type.json()["error"]["code"] == "VALIDATION_ERROR"

    by_parent_category = anonymous.get(
        "/api/v1/specialists/", {"category": "engineers"}
    ).json()
    assert [item["slug"] for item in by_parent_category["results"]] == [
        "arash-structural"
    ]
    by_child_category = anonymous.get(
        "/api/v1/specialists/", {"category": "facade"}
    ).json()
    assert [item["slug"] for item in by_child_category["results"]] == [
        "arash-structural"
    ]
    by_contractor_category = anonymous.get(
        "/api/v1/specialists/", {"category": "contractors"}
    ).json()
    assert [item["slug"] for item in by_contractor_category["results"]] == [
        "bahram-contractor"
    ]
    missing_category = anonymous.get(
        "/api/v1/specialists/", {"category": "unknown-category"}
    )
    assert missing_category.status_code == 400
    assert missing_category.json()["error"]["code"] == "VALIDATION_ERROR"

    by_city = anonymous.get("/api/v1/specialists/", {"city": "تهران"}).json()
    assert by_city["count"] == 2
    by_karaj = anonymous.get("/api/v1/specialists/", {"city": "کرج"}).json()
    assert [item["slug"] for item in by_karaj["results"]] == ["arash-structural"]
    empty_city = anonymous.get("/api/v1/specialists/", {"city": "شیراز"}).json()
    assert empty_city["count"] == 0
    combined = anonymous.get(
        "/api/v1/specialists/",
        {"type": "ENGINEER", "city": "تهران", "category": "facade"},
    ).json()
    assert [item["slug"] for item in combined["results"]] == ["arash-structural"]

    by_search = anonymous.get("/api/v1/specialists/", {"search": "آرش"}).json()
    assert [item["slug"] for item in by_search["results"]] == ["arash-structural"]
    by_tag = anonymous.get("/api/v1/specialists/", {"search": "نما"}).json()
    assert [item["slug"] for item in by_tag["results"]] == ["arash-structural"]

    detail = anonymous.get("/api/v1/specialists/arash-structural/")
    assert detail.status_code == 200
    detail_body = detail.json()
    assert detail_body["full_name"] == "مهندس آرش"
    assert detail_body["resume_summary"] == "سابقه اجرای پروژه‌های مسکونی"
    assert len(detail_body["portfolio_items"]) == 1
    assert detail_body["portfolio_items"][0]["media_keys"] == [
        "public/specialists/arash-project.jpg"
    ]
    assert all_key_names(detail_body).isdisjoint({"internal_phone"})
    assert "+989121112233" not in detail.content.decode("utf-8")
    assert anonymous.get("/api/v1/specialists/inactive-engineer/").status_code == 404
    assert anonymous.get("/api/v1/specialists/unknown-slug/").status_code == 404


def test_admin_specialist_crud_portfolio_audit_and_rbac(
    content_manager,
    customer_client,
    manager_client,
    admin_client,
    operator_client,
    super_admin,
):
    cat1 = make_specialist_category("مهندس سازه", "structural")
    cat2 = make_specialist_category("مهندس نما", "facade")
    url = "/api/v1/admin/specialists/"
    payload = {
        "full_name": "مهندس سارا",
        "slug": "sara-engineer",
        "specialist_type": "ENGINEER",
        "categories": [str(cat1.id)],
        "operating_cities": ["تهران", "اصفهان"],
        "bio": "مهندس سازه با تجربه",
        "specialty_tags": ["بتن", "فولاد"],
        "experience_years": 8,
        "resume_summary": "خلاصه رزومه",
        "avatar_key": "public/specialists/sara.jpg",
        "internal_phone": "+989121234567",
        "is_active": True,
    }
    assert APIClient().post(url, payload, format="json").status_code == 401
    assert customer_client.post(url, payload, format="json").status_code == 403
    assert operator_client.post(url, payload, format="json").status_code == 403
    assert operator_client.get(url).status_code == 403

    created = manager_client.post(url, payload, format="json")
    assert created.status_code == 201, created.content
    body = created.json()
    specialist_id = body["id"]
    assert body["full_name"] == "مهندس سارا"
    assert body["internal_phone"] == "+989121234567"
    assert body["categories"] == [str(cat1.id)]
    assert body["category_details"] == [
        {"id": str(cat1.id), "name": "مهندس سازه", "slug": "structural"}
    ]
    assert body["operating_cities"] == ["تهران", "اصفهان"]
    assert body["specialty_tags"] == ["بتن", "فولاد"]
    assert body["portfolio_items"] == []
    log = AuditLog.objects.get(action="specialist.create")
    assert log.actor == content_manager
    assert log.entity_type == "Specialist"
    assert str(log.entity_id) == specialist_id
    assert log.changes["after"]["internal_phone"] == "+989121234567"

    duplicate = manager_client.post(url, payload, format="json")
    assert duplicate.status_code == 400
    assert duplicate.json()["error"]["code"] == "VALIDATION_ERROR"
    bad_type = manager_client.post(
        url, {**payload, "slug": "bad-type", "specialist_type": "OTHER"}, format="json"
    )
    assert bad_type.status_code == 400
    assert bad_type.json()["error"]["code"] == "VALIDATION_ERROR"

    anonymous_list = APIClient().get(url)
    assert anonymous_list.status_code == 401
    assert admin_client.get(url).status_code == 200
    assert client_for(super_admin).get(url).status_code == 200
    search = manager_client.get(url, {"search": "سارا"}).json()
    assert len(search) == 1
    assert search[0]["internal_phone"] == "+989121234567"

    patched = admin_client.patch(
        f"{url}{specialist_id}/",
        {
            "bio": "توضیحات جدید",
            "operating_cities": ["تهران"],
            "categories": [str(cat1.id), str(cat2.id)],
        },
        format="json",
    )
    assert patched.status_code == 200, patched.content
    patched_body = patched.json()
    assert patched_body["bio"] == "توضیحات جدید"
    assert set(patched_body["categories"]) == {str(cat1.id), str(cat2.id)}
    assert patched_body["operating_cities"] == ["تهران"]
    update_log = AuditLog.objects.get(action="specialist.update")
    assert update_log.changes["before"]["bio"] == "مهندس سازه با تجربه"
    assert update_log.changes["after"]["bio"] == "توضیحات جدید"

    portfolio_url = f"{url}{specialist_id}/portfolio/"
    assert (
        APIClient()
        .post(portfolio_url, {"title": "x"}, format="json")
        .status_code
        == 401
    )
    assert (
        operator_client.post(portfolio_url, {"title": "x"}, format="json").status_code
        == 403
    )
    portfolio = manager_client.post(
        portfolio_url,
        {
            "title": "پروژه مسکونی",
            "description": "اجرای کامل",
            "city": "تهران",
            "media_keys": ["public/portfolio/1.jpg", "public/portfolio/2.jpg"],
        },
        format="json",
    )
    assert portfolio.status_code == 201, portfolio.content
    portfolio_id = portfolio.json()["id"]
    assert portfolio.json()["media_keys"] == [
        "public/portfolio/1.jpg",
        "public/portfolio/2.jpg",
    ]
    portfolio_log = AuditLog.objects.get(action="specialist_portfolio.create")
    assert portfolio_log.entity_type == "SpecialistPortfolioItem"
    assert str(portfolio_log.entity_id) == portfolio_id

    portfolio_patch = manager_client.patch(
        f"{portfolio_url}{portfolio_id}/",
        {"title": "پروژه مسکونی ویرایش‌شده", "media_keys": ["public/portfolio/3.jpg"]},
        format="json",
    )
    assert portfolio_patch.status_code == 200
    assert portfolio_patch.json()["title"] == "پروژه مسکونی ویرایش‌شده"
    assert AuditLog.objects.filter(action="specialist_portfolio.update").count() == 1
    public_detail = APIClient().get("/api/v1/specialists/sara-engineer/").json()
    assert public_detail["portfolio_items"][0]["media_keys"] == [
        "public/portfolio/3.jpg"
    ]
    assert (
        manager_client.post(
            "/api/v1/admin/specialists/00000000-0000-0000-0000-000000000000/portfolio/",
            {"title": "x"},
            format="json",
        ).status_code
        == 404
    )
    assert operator_client.get(portfolio_url).status_code == 403
    assert manager_client.delete(f"{portfolio_url}{portfolio_id}/").status_code == 204
    assert AuditLog.objects.filter(action="specialist_portfolio.delete").count() == 1
    assert SpecialistPortfolioItem.objects.count() == 0

    assert manager_client.delete(f"{url}{specialist_id}/").status_code == 204
    assert not Specialist.objects.filter(pk=specialist_id).exists()
    delete_log = AuditLog.objects.get(action="specialist.delete")
    assert delete_log.changes["after"] is None

    specialist_with_request = make_specialist(
        "مهندس دارای درخواست",
        "has-request",
        categories=[cat1],
        internal_phone="+989121234500",
    )
    create_request_via_api(customer_client, specialist_with_request)
    blocked_delete = manager_client.delete(
        f"{url}{specialist_with_request.id}/"
    )
    assert blocked_delete.status_code == 409
    assert blocked_delete.json()["error"]["code"] == "CONFLICT"
    assert ProjectRequest.objects.count() == 1
