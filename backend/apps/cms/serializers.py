from decimal import Decimal

from rest_framework import serializers

from .models import TeamPortfolio, TeamService, TeamServiceLead


class PublicTeamPortfolioSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeamPortfolio
        fields = [
            "id",
            "title",
            "slug",
            "category_label",
            "description",
            "location",
            "completion_year",
            "media_keys",
        ]
        read_only_fields = fields


class AdminTeamPortfolioSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeamPortfolio
        fields = [
            "id",
            "title",
            "slug",
            "category_label",
            "description",
            "location",
            "completion_year",
            "media_keys",
            "is_active",
            "sort_order",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
        extra_kwargs = {
            "description": {"required": False},
            "location": {"required": False},
            "completion_year": {"required": False, "allow_null": True},
            "media_keys": {"required": False},
            "is_active": {"required": False},
            "sort_order": {"required": False},
        }
        validators = []


class PublicTeamServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeamService
        fields = [
            "id",
            "title",
            "slug",
            "summary",
            "description",
            "features",
            "media_keys",
        ]
        read_only_fields = fields


class AdminTeamServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeamService
        fields = [
            "id",
            "title",
            "slug",
            "summary",
            "description",
            "features",
            "media_keys",
            "is_active",
            "sort_order",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
        extra_kwargs = {
            "summary": {"required": False},
            "description": {"required": False},
            "features": {"required": False},
            "media_keys": {"required": False},
            "is_active": {"required": False},
            "sort_order": {"required": False},
        }
        validators = []


class TeamServiceLeadCreateSerializer(serializers.Serializer):
    service_type = serializers.CharField(max_length=200)
    project_city = serializers.CharField(max_length=100)
    area_sqm = serializers.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal("0.01")
    )
    description = serializers.CharField(
        required=False, allow_blank=True, default=""
    )


class TeamServiceLeadSerializer(serializers.ModelSerializer):
    class Meta:
        model = TeamServiceLead
        fields = [
            "id",
            "tracking_code",
            "service_type",
            "project_city",
            "area_sqm",
            "description",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class AdminTeamServiceLeadSerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()

    class Meta:
        model = TeamServiceLead
        fields = [
            "id",
            "tracking_code",
            "user",
            "service_type",
            "project_city",
            "area_sqm",
            "description",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_user(self, obj) -> dict:
        return {
            "id": str(obj.user_id),
            "phone_number": obj.user.phone_number,
            "full_name": obj.user.full_name or "",
        }


class AdminTeamLeadStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=TeamServiceLead.Status.choices)
