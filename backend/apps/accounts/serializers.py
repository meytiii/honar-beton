import re

from rest_framework import serializers

from .models import AdminRole, AuditLog, User
from .permissions import PERMISSION_CODE_RE
from .phone import normalize_phone

NATIONAL_ID_RE = re.compile(r"^\d{10}$")


class PhoneNumberField(serializers.CharField):
    default_error_messages = {
        "required": "شماره موبایل الزامی است.",
        "blank": "شماره موبایل الزامی است.",
        "null": "شماره موبایل الزامی است.",
    }

    def to_internal_value(self, data):
        value = super().to_internal_value(data)
        try:
            return normalize_phone(value)
        except ValueError as exc:
            raise serializers.ValidationError(str(exc)) from exc


class RoleBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminRole
        fields = ("id", "name")


class UserProfileSerializer(serializers.ModelSerializer):
    role = RoleBriefSerializer(read_only=True)
    permissions = serializers.SerializerMethodField()
    full_name = serializers.CharField(
        required=False, allow_null=True, allow_blank=True, max_length=150
    )
    national_id = serializers.CharField(
        required=False, allow_null=True, allow_blank=True, max_length=10
    )
    company_name = serializers.CharField(
        required=False, allow_null=True, allow_blank=True, max_length=150
    )

    class Meta:
        model = User
        fields = (
            "id",
            "phone_number",
            "full_name",
            "national_id",
            "company_name",
            "is_active",
            "is_staff",
            "role",
            "permissions",
            "date_joined",
        )
        read_only_fields = (
            "id",
            "phone_number",
            "is_active",
            "is_staff",
            "role",
            "date_joined",
        )

    def get_permissions(self, obj) -> list[str]:
        if obj.role_id and obj.role:
            return list(obj.role.permissions or [])
        return []

    @staticmethod
    def _clean_optional_text(value):
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    def validate_full_name(self, value):
        return self._clean_optional_text(value)

    def validate_company_name(self, value):
        return self._clean_optional_text(value)

    def validate_national_id(self, value):
        if value is None or not value.strip():
            return None
        cleaned = value.strip()
        if not NATIONAL_ID_RE.match(cleaned):
            raise serializers.ValidationError("کد ملی باید شامل ۱۰ رقم باشد.")
        return cleaned


class OTPRequestSerializer(serializers.Serializer):
    phone_number = PhoneNumberField()


class OTPVerifySerializer(serializers.Serializer):
    phone_number = PhoneNumberField()
    code = serializers.RegexField(
        r"^\d{5}$",
        error_messages={
            "required": "کد تایید الزامی است.",
            "blank": "کد تایید الزامی است.",
            "invalid": "کد تایید باید ۵ رقم باشد.",
        },
    )


class OTPRequestResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    expires_in = serializers.IntegerField()
    resend_after = serializers.IntegerField()


class OTPVerifyResponseSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()
    user = UserProfileSerializer()


class AdminRoleSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(read_only=True)
    name = serializers.CharField(
        max_length=100,
        error_messages={
            "required": "نام نقش الزامی است.",
            "blank": "نام نقش الزامی است.",
        },
    )
    permissions = serializers.ListField(
        child=serializers.CharField(max_length=100),
        required=False,
    )

    class Meta:
        model = AdminRole
        fields = ("id", "name", "permissions")

    def validate_name(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError("نام نقش الزامی است.")
        queryset = AdminRole.objects.filter(name=cleaned)
        if self.instance is not None:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError("نقشی با این نام از قبل وجود دارد.")
        return cleaned

    def validate_permissions(self, value):
        cleaned = []
        for codename in value:
            if not PERMISSION_CODE_RE.match(codename):
                raise serializers.ValidationError(
                    f"کد مجوز نامعتبر است: {codename}"
                )
            if codename not in cleaned:
                cleaned.append(codename)
        return cleaned


class StaffCreateSerializer(serializers.Serializer):
    phone_number = PhoneNumberField()
    full_name = serializers.CharField(
        required=False, allow_null=True, allow_blank=True, max_length=150
    )
    role = serializers.PrimaryKeyRelatedField(
        queryset=AdminRole.objects.all(),
        required=False,
        allow_null=True,
        error_messages={
            "does_not_exist": "نقش انتخاب‌شده وجود ندارد.",
            "incorrect_type": "شناسه نقش نامعتبر است.",
        },
    )

    def validate_full_name(self, value):
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class StaffUpdateSerializer(serializers.Serializer):
    full_name = serializers.CharField(
        required=False, allow_null=True, allow_blank=True, max_length=150
    )
    role = serializers.PrimaryKeyRelatedField(
        queryset=AdminRole.objects.all(),
        required=False,
        allow_null=True,
        error_messages={
            "does_not_exist": "نقش انتخاب‌شده وجود ندارد.",
            "incorrect_type": "شناسه نقش نامعتبر است.",
        },
    )
    is_active = serializers.BooleanField(required=False)

    def validate_full_name(self, value):
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class StaffReadSerializer(serializers.ModelSerializer):
    role = RoleBriefSerializer(read_only=True)
    role_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "phone_number",
            "full_name",
            "role",
            "role_name",
            "is_active",
            "is_staff",
            "date_joined",
        )

    def get_role_name(self, obj) -> str | None:
        return obj.role.name if obj.role_id else None


class AuditLogSerializer(serializers.ModelSerializer):
    actor_id = serializers.UUIDField(read_only=True)
    actor_phone = serializers.CharField(source="actor.phone_number", read_only=True)

    class Meta:
        model = AuditLog
        fields = (
            "id",
            "actor_id",
            "actor_phone",
            "action",
            "entity_type",
            "entity_id",
            "changes",
            "ip_address",
            "created_at",
        )
