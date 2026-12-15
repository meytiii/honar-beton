import uuid

import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import AdminRole, AuditLog, User

pytestmark = pytest.mark.django_db

ROLES_URL = "/api/v1/admin/roles/"
STAFF_URL = "/api/v1/admin/staff/"
AUDIT_URL = "/api/v1/admin/audit-logs/"
ME_URL = "/api/v1/me/"


def _client_for(user):
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(user)}")
    return client


def _role_map():
    return {role.name: role for role in AdminRole.objects.all()}


def _make_user(role=None, *, is_staff=False, phone="09120000001"):
    return User.objects.create_user(phone_number=phone, role=role, is_staff=is_staff)


def test_builtin_roles_are_seeded():
    roles = _role_map()
    assert set(roles) == {"SuperAdmin", "SalesManager", "OrderOperator", "ContentManager"}
    assert roles["SuperAdmin"].permissions == ["*"]
    assert "quotes.respond" in roles["SalesManager"].permissions
    assert "orders.edit_post_deposit" in roles["SalesManager"].permissions
    assert "orders.edit_post_deposit" not in roles["OrderOperator"].permissions
    assert "catalog.manage" in roles["ContentManager"].permissions


def test_admin_permission_checks_role_staff_and_active_flags():
    roles = _role_map()
    content = _make_user(roles["ContentManager"], is_staff=True)
    assert content.has_admin_permission("catalog.manage")
    assert not content.has_admin_permission("quotes.respond")

    active_flag_off = _make_user(roles["SuperAdmin"], is_staff=True, phone="09120000002")
    active_flag_off.is_active = False
    assert not active_flag_off.has_admin_permission("catalog.manage")

    not_staff = _make_user(roles["SuperAdmin"], is_staff=False, phone="09120000003")
    assert not not_staff.has_admin_permission("catalog.manage")

    superuser = User.objects.create_superuser("09120000004")
    assert superuser.has_admin_permission("anything.at_all")


def test_rbac_enforced_on_admin_endpoints():
    roles = _role_map()
    customer = _make_user(phone="09120000010")

    anonymous = APIClient().get(ROLES_URL)
    assert anonymous.status_code == 401
    assert anonymous.json()["error"]["code"] == "AUTHENTICATION_FAILED"

    customer_resp = _client_for(customer).get(ROLES_URL)
    assert customer_resp.status_code == 403
    assert customer_resp.json()["error"]["code"] == "PERMISSION_DENIED"

    content_manager = _make_user(
        roles["ContentManager"], is_staff=True, phone="09120000011"
    )
    content_client = _client_for(content_manager)
    assert content_client.get(ROLES_URL).status_code == 403
    assert content_client.get(AUDIT_URL).status_code == 403

    super_admin = _make_user(roles["SuperAdmin"], is_staff=True, phone="09120000012")
    response = _client_for(super_admin).get(ROLES_URL)
    assert response.status_code == 200
    assert {item["name"] for item in response.json()} == {
        "SuperAdmin",
        "SalesManager",
        "OrderOperator",
        "ContentManager",
    }

    operator = _make_user(roles["OrderOperator"], is_staff=True, phone="09120000013")
    assert _client_for(operator).get(ROLES_URL).status_code == 403


def test_role_crud_audit_log_and_immutability():
    roles = _role_map()
    super_admin = _make_user(roles["SuperAdmin"], is_staff=True)
    client = _client_for(super_admin)

    created = client.post(
        ROLES_URL,
        {"name": "QuoteReviewer", "permissions": ["quotes.respond"]},
        format="json",
    )
    assert created.status_code == 201
    role_id = created.json()["id"]
    role = AdminRole.objects.get(pk=role_id)
    assert role.permissions == ["quotes.respond"]

    create_log = AuditLog.objects.get(action="role.create")
    assert create_log.actor == super_admin
    assert create_log.entity_type == "AdminRole"
    assert str(create_log.entity_id) == role_id
    assert create_log.ip_address == "127.0.0.1"
    assert create_log.changes == {
        "before": {},
        "after": {
            "id": role_id,
            "name": "QuoteReviewer",
            "permissions": ["quotes.respond"],
        },
    }

    updated = client.patch(
        f"{ROLES_URL}{role_id}/",
        {"permissions": ["quotes.respond", "orders.view"]},
        format="json",
    )
    assert updated.status_code == 200
    role.refresh_from_db()
    assert role.name == "QuoteReviewer"
    assert role.permissions == ["quotes.respond", "orders.view"]

    update_log = AuditLog.objects.get(action="role.update")
    assert update_log.changes["before"]["permissions"] == ["quotes.respond"]
    assert update_log.changes["after"]["permissions"] == [
        "quotes.respond",
        "orders.view",
    ]

    audit_list = client.get(AUDIT_URL)
    assert audit_list.status_code == 200
    assert [item["action"] for item in audit_list.json()] == [
        "role.update",
        "role.create",
    ]

    with pytest.raises(TypeError):
        update_log.action = "tampered"
        update_log.save()
    with pytest.raises(TypeError):
        update_log.delete()
    with pytest.raises(TypeError):
        AuditLog.objects.filter(pk=update_log.pk).update(action="tampered")
    with pytest.raises(TypeError):
        AuditLog.objects.all().delete()

    deleted = client.delete(f"{ROLES_URL}{role_id}/")
    assert deleted.status_code == 204
    assert not AdminRole.objects.filter(pk=role_id).exists()
    delete_log = AuditLog.objects.get(action="role.delete")
    assert str(delete_log.entity_id) == role_id
    assert delete_log.changes["before"]["name"] == "QuoteReviewer"
    assert delete_log.changes["after"] == {}


def test_role_validation_conflict_and_not_found_envelopes():
    roles = _role_map()
    super_admin = _make_user(roles["SuperAdmin"], is_staff=True)
    client = _client_for(super_admin)

    invalid = client.post(
        ROLES_URL,
        {"name": "BadRole", "permissions": ["not a permission"]},
        format="json",
    )
    assert invalid.status_code == 400
    assert invalid.json()["error"]["code"] == "VALIDATION_ERROR"
    assert not AdminRole.objects.filter(name="BadRole").exists()

    duplicate = client.post(
        ROLES_URL,
        {"name": "SuperAdmin", "permissions": []},
        format="json",
    )
    assert duplicate.status_code == 400
    assert duplicate.json()["error"]["code"] == "VALIDATION_ERROR"

    protected = client.delete(f"{ROLES_URL}{roles['SuperAdmin'].id}/")
    assert protected.status_code == 409
    assert protected.json()["error"]["code"] == "CONFLICT"
    assert AdminRole.objects.filter(name="SuperAdmin").exists()

    missing = client.get(f"{ROLES_URL}{uuid.uuid4()}/")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "NOT_FOUND"


def test_staff_create_update_deactivate_and_audit():
    roles = _role_map()
    super_admin = _make_user(roles["SuperAdmin"], is_staff=True)
    client = _client_for(super_admin)

    created = client.post(
        STAFF_URL,
        {
            "phone_number": "09351234567",
            "full_name": "Staff One",
            "role": str(roles["ContentManager"].id),
        },
        format="json",
    )
    assert created.status_code == 201
    data = created.json()
    assert data["phone_number"] == "+989351234567"
    assert data["role_name"] == "ContentManager"
    assert data["is_staff"] is True

    staff = User.objects.get(phone_number="+989351234567")
    assert staff.is_staff
    assert not staff.has_usable_password()
    create_log = AuditLog.objects.get(action="staff.create")
    assert create_log.actor == super_admin
    assert create_log.entity_type == "User"
    assert str(create_log.entity_id) == str(staff.id)

    updated = client.patch(
        f"{STAFF_URL}{staff.id}/",
        {
            "full_name": "Staff Two",
            "role": str(roles["OrderOperator"].id),
        },
        format="json",
    )
    assert updated.status_code == 200
    assert updated.json()["full_name"] == "Staff Two"
    assert updated.json()["role_name"] == "OrderOperator"
    staff.refresh_from_db()
    assert staff.role.name == "OrderOperator"
    assert AuditLog.objects.filter(action="staff.update").exists()

    duplicate = client.post(
        STAFF_URL,
        {"phone_number": "09351234567"},
        format="json",
    )
    assert duplicate.status_code == 400
    assert duplicate.json()["error"]["code"] == "VALIDATION_ERROR"

    self_delete = client.delete(f"{STAFF_URL}{super_admin.id}/")
    assert self_delete.status_code == 409

    deactivated = client.delete(f"{STAFF_URL}{staff.id}/")
    assert deactivated.status_code == 204
    staff.refresh_from_db()
    assert not staff.is_active
    assert not staff.is_staff
    assert AuditLog.objects.filter(action="staff.deactivate", entity_id=staff.id).exists()


def test_me_returns_role_and_permissions_for_staff_user():
    roles = _role_map()
    staff = _make_user(roles["SalesManager"], is_staff=True)
    response = _client_for(staff).get(ME_URL)
    assert response.status_code == 200
    data = response.json()
    assert data["role"]["name"] == "SalesManager"
    assert "quotes.respond" in data["permissions"]
    assert data["is_staff"] is True
    assert data["phone_number"] == "+989120000001"
