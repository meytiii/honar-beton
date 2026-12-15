from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import (
    AdminRoleViewSet,
    AdminStaffViewSet,
    AuditLogViewSet,
    MeView,
    OTPRequestView,
    OTPVerifyView,
    RefreshTokenView,
)

router = SimpleRouter()
router.register("admin/roles", AdminRoleViewSet, basename="admin-role")
router.register("admin/staff", AdminStaffViewSet, basename="admin-staff")
router.register("admin/audit-logs", AuditLogViewSet, basename="admin-audit-log")

urlpatterns = [
    path("auth/otp/request/", OTPRequestView.as_view(), name="otp-request"),
    path("auth/otp/verify/", OTPVerifyView.as_view(), name="otp-verify"),
    path("auth/token/refresh/", RefreshTokenView.as_view(), name="token-refresh"),
    path("me/", MeView.as_view(), name="me"),
    *router.urls,
]
