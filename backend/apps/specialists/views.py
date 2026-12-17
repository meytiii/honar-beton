from django.db.models import Q
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet, ReadOnlyModelViewSet

from apps.accounts.permissions import HasAdminPermission
from apps.core.models import SystemSetting
from apps.core.pagination import StandardPageNumberPagination
from apps.core.serializers import SystemSettingSerializer
from apps.core.system_settings import update_system_settings

from . import selectors, services
from .models import (
    ProjectRequest,
    Specialist,
    SpecialistCategory,
    SpecialistPortfolioItem,
)
from .serializers import (
    AdminProjectRequestSerializer,
    AdminProjectRequestStatusSerializer,
    AdminSpecialistCategorySerializer,
    AdminSpecialistProposalSerializer,
    AdminSpecialistSerializer,
    AttachmentUploadResponseSerializer,
    AttachmentUploadSerializer,
    ProjectDecisionSerializer,
    ProjectRequestCreateSerializer,
    ProjectRequestSerializer,
    ProposalSubmitSerializer,
    PublicSpecialistDetailSerializer,
    PaginatedPublicSpecialistListSerializer,
    PublicSpecialistListSerializer,
    SpecialistCategoryTreeSerializer,
    SpecialistPortfolioItemSerializer,
    SpecialistProposalSerializer,
)


class PublicSpecialistCategoryTreeView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Specialists"],
        responses=SpecialistCategoryTreeSerializer(many=True),
    )
    def get(self, request):
        categories = selectors.specialist_category_tree()
        return Response(
            SpecialistCategoryTreeSerializer(categories, many=True).data
        )


class PublicSpecialistListView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Specialists"],
        parameters=[
            OpenApiParameter("type", str, OpenApiParameter.QUERY, enum=["ENGINEER", "CONTRACTOR"]),
            OpenApiParameter("category", str, OpenApiParameter.QUERY),
            OpenApiParameter("city", str, OpenApiParameter.QUERY),
            OpenApiParameter("search", str, OpenApiParameter.QUERY),
        ],
        responses=PaginatedPublicSpecialistListSerializer,
    )
    def get(self, request):
        queryset = selectors.list_public_specialists(request.query_params)
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(queryset, request)
        serializer = PublicSpecialistListSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class PublicSpecialistDetailView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Specialists"],
        responses=PublicSpecialistDetailSerializer,
    )
    def get(self, request, slug):
        specialist = selectors.get_public_specialist(slug)
        return Response(
            PublicSpecialistDetailSerializer(specialist).data
        )


class ProjectRequestUploadAttachmentView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(
        tags=["Specialists"],
        request=AttachmentUploadSerializer,
        responses={201: AttachmentUploadResponseSerializer},
    )
    def post(self, request):
        serializer = AttachmentUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        file_key = services.store_project_attachment(
            user=request.user,
            uploaded_file=serializer.validated_data["file"],
        )
        return Response(
            AttachmentUploadResponseSerializer({"file_key": file_key}).data,
            status=status.HTTP_201_CREATED,
        )


class ProjectRequestListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Specialists"],
        responses=ProjectRequestSerializer(many=True),
    )
    def get(self, request):
        requests = selectors.list_user_project_requests(request.user)
        return Response(ProjectRequestSerializer(requests, many=True).data)

    @extend_schema(
        tags=["Specialists"],
        request=ProjectRequestCreateSerializer,
        responses={201: ProjectRequestSerializer},
        description=(
            "Submit a project request to one specialist (specialist_id) or several "
            "specialists (specialist_ids). When multiple specialists are selected, one "
            "request per specialist is created and an array is returned."
        ),
    )
    def post(self, request):
        serializer = ProjectRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        created = services.submit_project_requests(
            user=request.user,
            specialists=data["specialists"],
            project_city=data["project_city"],
            property_type=data["property_type"],
            area_sqm=data["area_sqm"],
            operation_type=data["operation_type"],
            description=data.get("description", ""),
            attachments=data.get("attachments", []),
            request=request,
        )
        created = [
            selectors.get_user_project_request(request.user, item.id)
            for item in created
        ]
        if len(created) == 1:
            return Response(
                ProjectRequestSerializer(created[0]).data,
                status=status.HTTP_201_CREATED,
            )
        return Response(
            ProjectRequestSerializer(created, many=True).data,
            status=status.HTTP_201_CREATED,
        )


class ProjectRequestDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Specialists"], responses=ProjectRequestSerializer)
    def get(self, request, request_id):
        project_request = selectors.get_user_project_request(
            request.user, request_id
        )
        return Response(ProjectRequestSerializer(project_request).data)


class ProjectRequestDecideView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Specialists"],
        request=ProjectDecisionSerializer,
        responses=ProjectRequestSerializer,
    )
    def post(self, request, request_id):
        serializer = ProjectDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.decide_project_request(
            user=request.user,
            request_id=request_id,
            decision=serializer.validated_data["decision"],
            request=request,
        )
        project_request = selectors.get_user_project_request(
            request.user, request_id
        )
        return Response(ProjectRequestSerializer(project_request).data)


@extend_schema_view(
    list=extend_schema(tags=["Admin - Specialists"], responses=AdminSpecialistCategorySerializer(many=True)),
    retrieve=extend_schema(tags=["Admin - Specialists"], responses=AdminSpecialistCategorySerializer),
    create=extend_schema(tags=["Admin - Specialists"], responses={201: AdminSpecialistCategorySerializer}),
    update=extend_schema(tags=["Admin - Specialists"], responses=AdminSpecialistCategorySerializer),
    partial_update=extend_schema(tags=["Admin - Specialists"], responses=AdminSpecialistCategorySerializer),
    destroy=extend_schema(tags=["Admin - Specialists"], responses={204: None}),
)
class AdminSpecialistCategoryViewSet(ModelViewSet):
    serializer_class = AdminSpecialistCategorySerializer
    permission_classes = [HasAdminPermission]
    required_permission = "specialists.manage"
    queryset = SpecialistCategory.objects.all().order_by("sort_order", "name")
    pagination_class = None

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        category = services.create_specialist_category(
            actor=request.user,
            name=data["name"],
            slug=data.get("slug") or None,
            parent=data.get("parent"),
            sort_order=data.get("sort_order", 0),
            request=request,
        )
        return Response(
            self.get_serializer(category).data,
            status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        category = services.update_specialist_category(
            actor=request.user,
            category=instance,
            data=dict(serializer.validated_data),
            request=request,
        )
        return Response(self.get_serializer(category).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        services.delete_specialist_category(
            actor=request.user, category=instance, request=request
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema_view(
    list=extend_schema(tags=["Admin - Specialists"]),
    retrieve=extend_schema(tags=["Admin - Specialists"]),
    create=extend_schema(tags=["Admin - Specialists"], responses={201: AdminSpecialistSerializer}),
    update=extend_schema(tags=["Admin - Specialists"]),
    partial_update=extend_schema(tags=["Admin - Specialists"]),
    destroy=extend_schema(tags=["Admin - Specialists"], responses={204: None}),
)
class AdminSpecialistViewSet(ModelViewSet):
    serializer_class = AdminSpecialistSerializer
    permission_classes = [HasAdminPermission]
    required_permission = "specialists.manage"
    queryset = Specialist.objects.all()
    pagination_class = None

    def get_queryset(self):
        queryset = selectors.admin_specialist_queryset()
        type_raw = (self.request.query_params.get("type") or "").strip().upper()
        if type_raw in Specialist.SpecialistType.values:
            queryset = queryset.filter(specialist_type=type_raw)
        search = (self.request.query_params.get("search") or "").strip()
        if search:
            queryset = queryset.filter(
                Q(full_name__icontains=search)
                | Q(slug__icontains=search)
                | Q(internal_phone__icontains=search)
            )
        return queryset.order_by("-is_active", "full_name", "id")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        specialist = services.create_specialist(
            actor=request.user,
            data=dict(serializer.validated_data),
            request=request,
        )
        specialist = selectors.get_admin_specialist(specialist.id)
        return Response(
            self.get_serializer(specialist).data,
            status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        specialist = services.update_specialist(
            actor=request.user,
            specialist=instance,
            data=dict(serializer.validated_data),
            request=request,
        )
        specialist = selectors.get_admin_specialist(specialist.id)
        return Response(self.get_serializer(specialist).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        services.delete_specialist(
            actor=request.user, specialist=instance, request=request
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema_view(
    list=extend_schema(tags=["Admin - Specialists"]),
    retrieve=extend_schema(tags=["Admin - Specialists"]),
    create=extend_schema(tags=["Admin - Specialists"], responses={201: SpecialistPortfolioItemSerializer}),
    update=extend_schema(tags=["Admin - Specialists"]),
    partial_update=extend_schema(tags=["Admin - Specialists"]),
    destroy=extend_schema(tags=["Admin - Specialists"], responses={204: None}),
)
class AdminSpecialistPortfolioViewSet(ModelViewSet):
    serializer_class = SpecialistPortfolioItemSerializer
    permission_classes = [HasAdminPermission]
    required_permission = "specialists.manage"
    queryset = SpecialistPortfolioItem.objects.all()
    pagination_class = None

    def _specialist(self):
        return selectors.get_admin_specialist(self.kwargs["specialist_id"])

    def get_queryset(self):
        specialist = self._specialist()
        return specialist.portfolio_items.all().order_by("created_at", "id")

    def create(self, request, *args, **kwargs):
        specialist = self._specialist()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = services.create_portfolio_item(
            actor=request.user,
            specialist=specialist,
            data=dict(serializer.validated_data),
            request=request,
        )
        return Response(
            self.get_serializer(item).data,
            status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        specialist = self._specialist()
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        item = services.update_portfolio_item(
            actor=request.user,
            specialist=specialist,
            item=instance,
            data=dict(serializer.validated_data),
            request=request,
        )
        return Response(self.get_serializer(item).data)

    def destroy(self, request, *args, **kwargs):
        specialist = self._specialist()
        instance = self.get_object()
        services.delete_portfolio_item(
            actor=request.user,
            specialist=specialist,
            item=instance,
            request=request,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema_view(
    list=extend_schema(
        tags=["Admin - Specialists"],
        parameters=[
            OpenApiParameter("status", str, OpenApiParameter.QUERY),
            OpenApiParameter("search", str, OpenApiParameter.QUERY),
        ],
        responses=AdminProjectRequestSerializer(many=True),
    ),
    retrieve=extend_schema(
        tags=["Admin - Specialists"], responses=AdminProjectRequestSerializer
    ),
)
class AdminSpecialistRequestViewSet(ReadOnlyModelViewSet):
    serializer_class = AdminProjectRequestSerializer
    permission_classes = [HasAdminPermission]
    required_permission = "specialists.manage"
    queryset = ProjectRequest.objects.all()
    pagination_class = None

    def get_queryset(self):
        return selectors.list_admin_project_requests(self.request.query_params)


class AdminSpecialistProposalView(APIView):
    permission_classes = [HasAdminPermission]
    required_permission = "specialists.manage"

    @extend_schema(
        tags=["Admin - Specialists"],
        request=ProposalSubmitSerializer,
        responses={
            200: AdminSpecialistProposalSerializer,
            201: AdminSpecialistProposalSerializer,
        },
    )
    def post(self, request, request_id):
        project_request = selectors.get_admin_project_request(request_id)
        serializer = ProposalSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        proposal = services.submit_proposal(
            actor=request.user,
            project_request=project_request,
            proposed_price=data["proposed_price"],
            estimated_duration=data["estimated_duration"],
            execution_terms=data.get("execution_terms", ""),
            admin_notes=data.get("admin_notes", ""),
            request=request,
        )
        response_status = (
            status.HTTP_201_CREATED
            if getattr(proposal, "was_created", False)
            else status.HTTP_200_OK
        )
        return Response(
            AdminSpecialistProposalSerializer(proposal).data,
            status=response_status,
        )


class AdminSpecialistRequestStatusView(APIView):
    permission_classes = [HasAdminPermission]
    required_permission = "specialists.manage"

    @extend_schema(
        tags=["Admin - Specialists"],
        request=AdminProjectRequestStatusSerializer,
        responses=AdminProjectRequestSerializer,
    )
    def patch(self, request, request_id):
        project_request = selectors.get_admin_project_request(request_id)
        serializer = AdminProjectRequestStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.admin_update_request_status(
            actor=request.user,
            project_request=project_request,
            status=serializer.validated_data["status"],
            request=request,
        )
        project_request = selectors.get_admin_project_request(request_id)
        return Response(AdminProjectRequestSerializer(project_request).data)


class AdminSystemSettingsView(APIView):
    permission_classes = [HasAdminPermission]
    required_permission = "specialists.manage"

    @extend_schema(tags=["Admin - Settings"], responses=SystemSettingSerializer)
    def get(self, request):
        setting = SystemSetting.get_solo()
        return Response(SystemSettingSerializer(setting).data)

    @extend_schema(
        tags=["Admin - Settings"],
        request=SystemSettingSerializer,
        responses=SystemSettingSerializer,
    )
    def patch(self, request):
        setting = SystemSetting.get_solo()
        serializer = SystemSettingSerializer(setting, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        setting = update_system_settings(
            actor=request.user,
            data=dict(serializer.validated_data),
            request=request,
        )
        return Response(SystemSettingSerializer(setting).data)
