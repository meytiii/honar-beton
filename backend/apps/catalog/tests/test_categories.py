import uuid

import pytest

from apps.accounts.models import AuditLog
from apps.catalog.models import Category, Product

from .helpers import client_for, make_category, make_customer, make_product, make_staff

pytestmark = pytest.mark.django_db

CATEGORY_URL = "/api/v1/admin/catalog/categories/"


@pytest.fixture
def admin_client():
    return client_for(make_staff("ContentManager", "09130000001"))


def test_recursive_category_tree_paths_and_public_nesting(admin_client):
    root = admin_client.post(
        CATEGORY_URL,
        {"name": "مصالح ساختمانی", "slug": "materials", "sort_order": 2},
        format="json",
    )
    assert root.status_code == 201
    root_data = root.json()
    root_id = root_data["id"]
    assert root_data["path"] == f"/{root_id}/"
    assert root_data["slug"] == "materials"

    child = admin_client.post(
        CATEGORY_URL,
        {"name": "سیمان", "slug": "cement", "parent": root_id, "sort_order": 1},
        format="json",
    )
    assert child.status_code == 201
    child_id = child.json()["id"]
    assert child.json()["path"] == f"/{root_id}/{child_id}/"

    grandchild = admin_client.post(
        CATEGORY_URL,
        {"name": "سیمان پاکتی", "slug": "bagged-cement", "parent": child_id},
        format="json",
    )
    assert grandchild.status_code == 201
    grandchild_id = grandchild.json()["id"]
    assert grandchild.json()["path"] == f"/{root_id}/{child_id}/{grandchild_id}/"

    tree = client_for(make_customer("09130000002")).get("/api/v1/catalog/categories/")
    assert tree.status_code == 200
    nodes = tree.json()
    assert len(nodes) == 1
    assert nodes[0]["slug"] == "materials"
    assert nodes[0]["children"][0]["slug"] == "cement"
    assert nodes[0]["children"][0]["children"][0]["slug"] == "bagged-cement"


def test_auto_generated_slugs_are_unique(admin_client):
    first = admin_client.post(CATEGORY_URL, {"name": "بلوک"}, format="json")
    second = admin_client.post(CATEGORY_URL, {"name": "بلوک"}, format="json")
    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["slug"] == "بلوک"
    assert second.json()["slug"] == "بلوک-2"
    assert Category.objects.count() == 2


def test_category_move_updates_descendant_paths_and_blocks_cycles(admin_client):
    root_a = make_category("ریشه الف", "root-a")
    child_a = make_category("فرزند الف", "child-a", parent=root_a)
    grandchild_a = make_category("نوه الف", "grandchild-a", parent=child_a)
    root_b = make_category("ریشه ب", "root-b")

    moved = admin_client.patch(
        f"{CATEGORY_URL}{child_a.id}/",
        {"parent": str(root_b.id)},
        format="json",
    )
    assert moved.status_code == 200
    assert moved.json()["path"] == f"/{root_b.id}/{child_a.id}/"
    grandchild_a.refresh_from_db()
    assert grandchild_a.path == f"/{root_b.id}/{child_a.id}/{grandchild_a.id}/"

    cycle = admin_client.patch(
        f"{CATEGORY_URL}{root_b.id}/",
        {"parent": str(child_a.id)},
        format="json",
    )
    assert cycle.status_code == 400
    assert cycle.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "parent" in cycle.json()["error"]["details"]

    self_parent = admin_client.patch(
        f"{CATEGORY_URL}{root_a.id}/",
        {"parent": str(root_a.id)},
        format="json",
    )
    assert self_parent.status_code == 400

    to_root = admin_client.patch(
        f"{CATEGORY_URL}{child_a.id}/",
        {"parent": None},
        format="json",
    )
    assert to_root.status_code == 200
    assert to_root.json()["path"] == f"/{child_a.id}/"
    grandchild_a.refresh_from_db()
    assert grandchild_a.path == f"/{child_a.id}/{grandchild_a.id}/"


def test_product_can_be_assigned_to_leaf_or_parent_and_delete_is_protected(admin_client):
    root = make_category("ریشه", "root")
    leaf = make_category("برگ", "leaf", parent=root)
    other = make_category("دیگر", "other")

    at_parent = admin_client.post(
        "/api/v1/admin/catalog/products/",
        {"category": str(root.id), "name": "محصول والد", "slug": "parent-product"},
        format="json",
    )
    assert at_parent.status_code == 201
    at_leaf = admin_client.post(
        "/api/v1/admin/catalog/products/",
        {"category": str(leaf.id), "name": "محصول برگ", "slug": "leaf-product"},
        format="json",
    )
    assert at_leaf.status_code == 201

    delete_parent = admin_client.delete(f"{CATEGORY_URL}{root.id}/")
    assert delete_parent.status_code == 409
    assert delete_parent.json()["error"]["code"] == "CONFLICT"

    delete_leaf = admin_client.delete(f"{CATEGORY_URL}{leaf.id}/")
    assert delete_leaf.status_code == 409

    delete_empty = admin_client.delete(f"{CATEGORY_URL}{other.id}/")
    assert delete_empty.status_code == 204
    assert not Category.objects.filter(pk=other.id).exists()

    audit_actions = set(AuditLog.objects.values_list("action", flat=True))
    assert "category.delete" in audit_actions


def test_category_move_rejected_when_descendant_product_specs_become_invalid(admin_client):
    from apps.catalog.models import CategoryAttribute

    target_parent = make_category("والد با ویژگی", "target-parent")
    CategoryAttribute.objects.create(
        category=target_parent,
        name="برند",
        code="brand",
        data_type="TEXT",
        is_required=True,
    )
    moving = make_category("دسته منتقل‌شونده", "moving")
    product = make_product(moving, "محصول", "product")
    assert product.specifications == {}

    response = admin_client.patch(
        f"{CATEGORY_URL}{moving.id}/",
        {"parent": str(target_parent.id)},
        format="json",
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "products" in response.json()["error"]["details"]
    moving.refresh_from_db()
    assert moving.parent_id is None
    assert moving.path == f"/{moving.id}/"


def test_move_category_with_compatible_product_succeeds(admin_client):
    from apps.catalog.models import CategoryAttribute

    target_parent = make_category("والد", "target")
    CategoryAttribute.objects.create(
        category=target_parent,
        name="برند",
        code="brand",
        data_type="TEXT",
        is_required=True,
    )
    moving = Category.objects.create(name="منتقل", slug="moving-ok")
    product = make_product(moving, "محصول", "product-ok")
    product.specifications = {"brand": "ABC"}
    product.save(update_fields=["specifications"])

    response = admin_client.patch(
        f"{CATEGORY_URL}{moving.id}/",
        {"parent": str(target_parent.id)},
        format="json",
    )
    assert response.status_code == 200
    assert response.json()["path"] == f"/{target_parent.id}/{moving.id}/"


def test_duplicate_slug_and_unknown_parent_validation(admin_client):
    existing = make_category("الف", "dup-slug")
    duplicate = admin_client.post(
        CATEGORY_URL,
        {"name": "ب", "slug": "dup-slug"},
        format="json",
    )
    assert duplicate.status_code == 400
    assert "slug" in duplicate.json()["error"]["details"]

    missing_parent = admin_client.post(
        CATEGORY_URL,
        {"name": "ج", "parent": str(uuid.uuid4())},
        format="json",
    )
    assert missing_parent.status_code == 400
    assert "parent" in missing_parent.json()["error"]["details"]

    updated = admin_client.patch(
        f"{CATEGORY_URL}{existing.id}/",
        {"slug": "new-slug", "sort_order": 5},
        format="json",
    )
    assert updated.status_code == 200
    assert updated.json()["slug"] == "new-slug"
    assert updated.json()["sort_order"] == 5
    assert updated.json()["path"] == f"/{existing.id}/"
