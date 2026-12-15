import re

from rest_framework.permissions import BasePermission

PERMISSION_CODE_RE = re.compile(r"^(?:\*|[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*)$")

BUILTIN_ROLE_PERMISSIONS = {
    "SuperAdmin": ["*"],
    "SalesManager": [
        "catalog.manage",
        "quotes.respond",
        "orders.view",
        "orders.set_shipping",
        "orders.edit_post_deposit",
        "orders.change_status",
        "payments.record_manual",
        "payments.update_status",
        "specialists.manage",
        "cms.manage",
        "reports.view",
    ],
    "OrderOperator": [
        "orders.view",
        "orders.set_shipping",
        "orders.change_status",
        "payments.record_manual",
        "payments.update_status",
    ],
    "ContentManager": [
        "catalog.manage",
        "specialists.manage",
        "cms.manage",
    ],
}


class HasAdminPermission(BasePermission):
    message = "شما مجوز انجام این عملیات را ندارید."

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated or not (user.is_active and user.is_staff):
            return False
        required_permission = getattr(view, "required_permission", None)
        if required_permission is None:
            return True
        return user.has_admin_permission(required_permission)
