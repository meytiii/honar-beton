from django.conf import settings
from django.db.models import Q
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet, ReadOnlyModelViewSet
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.views import TokenRefreshView

from . import services
from .models import AdminRole, AuditLog, User
from .permissions import HasAdminPermission
from .serializers import (
    AdminRoleSerializer,
    AuditLogSerializer,
    OTPRequestResponseSerializer,
    OTPRequestSerializer,
    OTPVerifyResponseSerializer,
    OTPVerifySerializer,
    StaffCreateSerializer,
    StaffReadSerializer,
    StaffUpdateSerializer,
    UserProfileSerializer,
)


class OTPRequestView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Auth"],
        request=OTPRequestSerializer,
        responses={200: OTPRequestResponseSerializer},
    )
    def post(self, request):
        serializer = OTPRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.request_otp(serializer.validated_data["phone_number"])
        return Response(
            {
                "message": "کد تایید ارسال شد.",
                "expires_in": settings.OTP_TTL_SECONDS,
                "resend_after": settings.OTP_RATE_LIMIT_SECONDS,
            }
        )


class OTPVerifyView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Auth"],
        request=OTPVerifySerializer,
        responses={200: OTPVerifyResponseSerializer},
    )
    def post(self, request):
        serializer = OTPVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user, access, refresh = services.verify_otp(
            serializer.validated_data["phone_number"],
            serializer.validated_data["code"],
        )
        return Response(
            {
                "access": access,
                "refresh": refresh,
                "user": UserProfileSerializer(user).data,
            }
        )


class RefreshTokenView(TokenRefreshView):
    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Auth"],
        request=TokenRefreshSerializer,
        responses={200: TokenRefreshSerializer},
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Profile"], responses=UserProfileSerializer)
    def get(self, request):
        return Response(UserProfileSerializer(request.user).data)

    @extend_schema(
        tags=["Profile"],
        request=UserProfileSerializer,
        responses=UserProfileSerializer,
    )
    def patch(self, request):
        serializer = UserProfileSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


@extend_schema_view(
    list=extend_schema(tags=["Admin - RBAC"]),
    retrieve=extend_schema(tags=["Admin - RBAC"]),
    create=extend_schema(tags=["Admin - RBAC"]),
    update=extend_schema(tags=["Admin - RBAC"]),
    partial_update=extend_schema(tags=["Admin - RBAC"]),
    destroy=extend_schema(tags=["Admin - RBAC"]),
)
class AdminRoleViewSet(ModelViewSet):
    serializer_class = AdminRoleSerializer
    permission_classes = [HasAdminPermission]
    required_permission = "roles.manage"
    queryset = AdminRole.objects.all().order_by("name")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        role = services.create_role(
            actor=request.user,
            name=serializer.validated_data["name"],
            permissions=serializer.validated_data.get("permissions", []),
            request=request,
        )
        return Response(self.get_serializer(role).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        role = services.update_role(
            actor=request.user,
            role=instance,
            name=serializer.validated_data.get("name"),
            permissions=serializer.validated_data.get("permissions"),
            request=request,
        )
        return Response(self.get_serializer(role).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        services.delete_role(actor=request.user, role=instance, request=request)
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema_view(
    list=extend_schema(tags=["Admin - Staff"], responses=StaffReadSerializer(many=True)),
    retrieve=extend_schema(tags=["Admin - Staff"], responses=StaffReadSerializer),
    create=extend_schema(
        tags=["Admin - Staff"],
        request=StaffCreateSerializer,
        responses={201: StaffReadSerializer},
    ),
    update=extend_schema(
        tags=["Admin - Staff"],
        request=StaffUpdateSerializer,
        responses=StaffReadSerializer,
    ),
    partial_update=extend_schema(
        tags=["Admin - Staff"],
        request=StaffUpdateSerializer,
        responses=StaffReadSerializer,
    ),
    destroy=extend_schema(tags=["Admin - Staff"], responses={204: None}),
)
class AdminStaffViewSet(ModelViewSet):
    permission_classes = [HasAdminPermission]
    required_permission = "staff.manage"
    serializer_class = StaffReadSerializer

    def get_queryset(self):
        return (
            User.objects.filter(Q(is_staff=True) | Q(role__isnull=False))
            .select_related("role")
            .order_by("-date_joined")
        )

    def get_serializer_class(self):
        if self.action == "create":
            return StaffCreateSerializer
        if self.action in ("update", "partial_update"):
            return StaffUpdateSerializer
        return StaffReadSerializer

    def create(self, request, *args, **kwargs):
        serializer = StaffCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = services.create_staff(
            actor=request.user,
            request=request,
            **serializer.validated_data,
        )
        return Response(StaffReadSerializer(user).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = StaffUpdateSerializer(data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        user = services.update_staff(
            actor=request.user,
            user=instance,
            validated_data=serializer.validated_data,
            request=request,
        )
        return Response(StaffReadSerializer(user).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        services.deactivate_staff(actor=request.user, user=instance, request=request)
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema_view(
    list=extend_schema(tags=["Admin - Audit Logs"], responses=AuditLogSerializer(many=True)),
    retrieve=extend_schema(tags=["Admin - Audit Logs"], responses=AuditLogSerializer),
)
class AuditLogViewSet(ReadOnlyModelViewSet):
    serializer_class = AuditLogSerializer
    permission_classes = [HasAdminPermission]
    required_permission = "audit_logs.view"
    queryset = AuditLog.objects.select_related("actor").all()
