from decimal import Decimal

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from . import services
from .models import (
    ProjectRequest,
    Specialist,
    SpecialistCategory,
    SpecialistPortfolioItem,
    SpecialistProposal,
)


class SpecialistCategoryTreeSerializer(serializers.ModelSerializer):
    children = serializers.SerializerMethodField()

    class Meta:
        model = SpecialistCategory
        fields = ["id", "parent", "name", "slug", "path", "sort_order", "children"]
        read_only_fields = fields

    def get_children(self, obj) -> list[dict]:
        children = getattr(obj, "tree_children", [])
        return SpecialistCategoryTreeSerializer(children, many=True).data


class AdminSpecialistCategorySerializer(serializers.ModelSerializer):
    parent = serializers.PrimaryKeyRelatedField(
        queryset=SpecialistCategory.objects.all(),
        allow_null=True,
        required=False,
    )

    class Meta:
        model = SpecialistCategory
        fields = [
            "id",
            "parent",
            "name",
            "slug",
            "path",
            "sort_order",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "path", "created_at", "updated_at"]
        extra_kwargs = {
            "slug": {"required": False},
            "sort_order": {"required": False},
        }
        validators = []


class SpecialistCategoryBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = SpecialistCategory
        fields = ["id", "name", "slug"]
        read_only_fields = fields


class SpecialistPortfolioItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = SpecialistPortfolioItem
        fields = [
            "id",
            "title",
            "description",
            "city",
            "media_keys",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class PublicSpecialistListSerializer(serializers.ModelSerializer):
    categories = SpecialistCategoryBriefSerializer(many=True, read_only=True)

    class Meta:
        model = Specialist
        fields = [
            "id",
            "full_name",
            "slug",
            "specialist_type",
            "categories",
            "operating_cities",
            "bio",
            "specialty_tags",
            "experience_years",
            "avatar_key",
        ]
        read_only_fields = fields


class PublicSpecialistDetailSerializer(PublicSpecialistListSerializer):
    portfolio_items = SpecialistPortfolioItemSerializer(many=True, read_only=True)

    class Meta(PublicSpecialistListSerializer.Meta):
        fields = PublicSpecialistListSerializer.Meta.fields + [
            "resume_summary",
            "portfolio_items",
        ]
        read_only_fields = fields


class PaginatedPublicSpecialistListSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    next = serializers.CharField(allow_null=True)
    previous = serializers.CharField(allow_null=True)
    results = PublicSpecialistListSerializer(many=True)


class AdminSpecialistSerializer(serializers.ModelSerializer):
    categories = serializers.PrimaryKeyRelatedField(
        queryset=SpecialistCategory.objects.all(),
        many=True,
        required=False,
    )
    category_details = SpecialistCategoryBriefSerializer(
        source="categories", many=True, read_only=True
    )
    portfolio_items = SpecialistPortfolioItemSerializer(many=True, read_only=True)

    class Meta:
        model = Specialist
        fields = [
            "id",
            "full_name",
            "slug",
            "specialist_type",
            "categories",
            "category_details",
            "operating_cities",
            "bio",
            "specialty_tags",
            "experience_years",
            "resume_summary",
            "avatar_key",
            "internal_phone",
            "is_active",
            "portfolio_items",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "category_details",
            "portfolio_items",
            "created_at",
            "updated_at",
        ]
        extra_kwargs = {
            "operating_cities": {"required": False},
            "specialty_tags": {"required": False},
            "bio": {"required": False},
            "resume_summary": {"required": False},
            "experience_years": {"required": False},
            "is_active": {"required": False},
            "internal_phone": {"required": False, "allow_null": True},
            "avatar_key": {"required": False, "allow_null": True},
            "categories": {"required": False},
        }


class AdminSpecialistBriefSerializer(serializers.ModelSerializer):
    categories = SpecialistCategoryBriefSerializer(many=True, read_only=True)

    class Meta:
        model = Specialist
        fields = [
            "id",
            "full_name",
            "slug",
            "specialist_type",
            "categories",
            "operating_cities",
            "internal_phone",
            "is_active",
        ]
        read_only_fields = fields


class AttachmentUploadSerializer(serializers.Serializer):
    file = serializers.FileField()


class AttachmentUploadResponseSerializer(serializers.Serializer):
    file_key = serializers.CharField()


class ProjectAttachmentUrlSerializer(serializers.Serializer):
    file_key = serializers.CharField()
    url = serializers.CharField()
    expires_in = serializers.IntegerField()


class SpecialistProposalSerializer(serializers.ModelSerializer):
    class Meta:
        model = SpecialistProposal
        fields = [
            "id",
            "proposed_price",
            "estimated_duration",
            "execution_terms",
            "admin_notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class AdminSpecialistProposalSerializer(serializers.ModelSerializer):
    project_request = serializers.UUIDField(source="project_request_id", read_only=True)
    submitted_by = serializers.UUIDField(source="submitted_by_id", read_only=True)

    class Meta:
        model = SpecialistProposal
        fields = [
            "id",
            "project_request",
            "proposed_price",
            "estimated_duration",
            "execution_terms",
            "admin_notes",
            "submitted_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class ProjectRequestCreateSerializer(serializers.Serializer):
    specialist_id = serializers.PrimaryKeyRelatedField(
        queryset=Specialist.objects.filter(is_active=True),
        required=False,
        write_only=True,
    )
    specialist_ids = serializers.PrimaryKeyRelatedField(
        queryset=Specialist.objects.filter(is_active=True),
        many=True,
        required=False,
        write_only=True,
    )
    specialists = serializers.PrimaryKeyRelatedField(
        queryset=Specialist.objects.filter(is_active=True),
        many=True,
        required=False,
        write_only=True,
    )
    project_city = serializers.CharField(max_length=100)
    property_type = serializers.CharField(max_length=100)
    area_sqm = serializers.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal("0.01")
    )
    operation_type = serializers.CharField(max_length=200)
    description = serializers.CharField(
        required=False, allow_blank=True, default=""
    )
    attachments = serializers.ListField(
        child=serializers.CharField(max_length=500),
        required=False,
        default=list,
    )

    def validate(self, attrs):
        selected = []
        if attrs.get("specialist_id") is not None:
            selected.append(attrs["specialist_id"])
        selected.extend(attrs.get("specialist_ids") or [])
        selected.extend(attrs.get("specialists") or [])
        if not selected:
            raise serializers.ValidationError(
                {"specialists": ["حداقل یک متخصص باید انتخاب شود."]}
            )
        attrs["specialists"] = selected
        return attrs


class ProjectRequestSerializer(serializers.ModelSerializer):
    specialist = PublicSpecialistDetailSerializer(read_only=True)
    proposal = serializers.SerializerMethodField()
    attachment_urls = serializers.SerializerMethodField()

    class Meta:
        model = ProjectRequest
        fields = [
            "id",
            "tracking_code",
            "status",
            "specialist",
            "project_city",
            "property_type",
            "area_sqm",
            "operation_type",
            "description",
            "attachments",
            "attachment_urls",
            "proposal",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    @extend_schema_field(SpecialistProposalSerializer(allow_null=True))
    def get_proposal(self, obj):
        try:
            proposal = obj.proposal
        except SpecialistProposal.DoesNotExist:
            return None
        if proposal is None:
            return None
        return SpecialistProposalSerializer(proposal).data

    @extend_schema_field(ProjectAttachmentUrlSerializer(many=True))
    def get_attachment_urls(self, obj):
        return services.build_attachment_urls(obj.attachments)


class AdminProjectRequestSerializer(serializers.ModelSerializer):
    employer = serializers.SerializerMethodField()
    specialist = AdminSpecialistBriefSerializer(read_only=True)
    proposal = serializers.SerializerMethodField()
    attachment_urls = serializers.SerializerMethodField()

    class Meta:
        model = ProjectRequest
        fields = [
            "id",
            "tracking_code",
            "status",
            "employer",
            "specialist",
            "project_city",
            "property_type",
            "area_sqm",
            "operation_type",
            "description",
            "attachments",
            "attachment_urls",
            "proposal",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_employer(self, obj) -> dict:
        return {
            "id": str(obj.employer_id),
            "phone_number": obj.employer.phone_number,
            "full_name": obj.employer.full_name or "",
        }

    @extend_schema_field(AdminSpecialistProposalSerializer(allow_null=True))
    def get_proposal(self, obj):
        try:
            proposal = obj.proposal
        except SpecialistProposal.DoesNotExist:
            return None
        if proposal is None:
            return None
        return AdminSpecialistProposalSerializer(proposal).data

    @extend_schema_field(ProjectAttachmentUrlSerializer(many=True))
    def get_attachment_urls(self, obj):
        return services.build_attachment_urls(obj.attachments)


class ProposalSubmitSerializer(serializers.Serializer):
    proposed_price = serializers.IntegerField(min_value=1)
    estimated_duration = serializers.CharField(max_length=100, allow_blank=False)
    execution_terms = serializers.CharField(required=False, allow_blank=True, default="")
    admin_notes = serializers.CharField(required=False, allow_blank=True, default="")


class AdminProjectRequestStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=[
            (ProjectRequest.Status.UNDER_REVIEW, "در حال بررسی"),
            (ProjectRequest.Status.CANCELLED, "لغوشده"),
        ]
    )


class ProjectDecisionSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(
        choices=[
            ("SELECT", "انتخاب پیشنهاد"),
            ("REJECT", "رد پیشنهاد"),
        ]
    )
