from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet, ViewSet

from apps.accounts.permissions import HasAdminPermission

from . import selectors, services
from .models import TeamPortfolio, TeamService, TeamServiceLead
from .serializers import (
    AdminTeamLeadStatusSerializer,
    AdminTeamPortfolioSerializer,
    AdminTeamServiceLeadSerializer,
    AdminTeamServiceSerializer,
    PublicTeamPortfolioSerializer,
    PublicTeamServiceSerializer,
    TeamServiceLeadCreateSerializer,
    TeamServiceLeadSerializer,
)


class PublicTeamPortfolioListView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Team"],
        parameters=[
            OpenApiParameter("category", str, OpenApiParameter.QUERY),
            OpenApiParameter("location", str, OpenApiParameter.QUERY),
            OpenApiParameter("year", int, OpenApiParameter.QUERY),
            OpenApiParameter("search", str, OpenApiParameter.QUERY),
        ],
        responses=PublicTeamPortfolioSerializer(many=True),
    )
    def get(self, request):
        items = selectors.list_public_portfolio(request.query_params)
        return Response(PublicTeamPortfolioSerializer(items, many=True).data)


class PublicTeamPortfolioDetailView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Team"], responses=PublicTeamPortfolioSerializer
    )
    def get(self, request, slug):
        item = selectors.get_public_portfolio(slug)
        return Response(PublicTeamPortfolioSerializer(item).data)


class PublicTeamServiceListView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Team"], responses=PublicTeamServiceSerializer(many=True)
    )
    def get(self, request):
        items = selectors.list_public_services()
        return Response(PublicTeamServiceSerializer(items, many=True).data)


class PublicTeamServiceDetailView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(tags=["Team"], responses=PublicTeamServiceSerializer)
    def get(self, request, slug):
        item = selectors.get_public_service(slug)
        return Response(PublicTeamServiceSerializer(item).data)


class TeamLeadCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Team"],
        request=TeamServiceLeadCreateSerializer,
        responses={201: TeamServiceLeadSerializer},
    )
    def post(self, request):
        serializer = TeamServiceLeadCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        lead = services.create_team_lead(
            user=request.user,
            service_type=data["service_type"],
            project_city=data["project_city"],
            area_sqm=data["area_sqm"],
            description=data.get("description", ""),
            request=request,
        )
        return Response(
            TeamServiceLeadSerializer(lead).data,
            status=status.HTTP_201_CREATED,
        )


@extend_schema_view(
    list=extend_schema(
        tags=["Admin - CMS"],
        parameters=[
            OpenApiParameter("category", str, OpenApiParameter.QUERY),
            OpenApiParameter("search", str, OpenApiParameter.QUERY),
        ],
        responses=AdminTeamPortfolioSerializer(many=True),
    ),
    retrieve=extend_schema(tags=["Admin - CMS"], responses=AdminTeamPortfolioSerializer),
    create=extend_schema(tags=["Admin - CMS"], responses={201: AdminTeamPortfolioSerializer}),
    update=extend_schema(tags=["Admin - CMS"], responses=AdminTeamPortfolioSerializer),
    partial_update=extend_schema(tags=["Admin - CMS"], responses=AdminTeamPortfolioSerializer),
    destroy=extend_schema(tags=["Admin - CMS"], responses={204: None}),
)
class AdminTeamPortfolioViewSet(ModelViewSet):
    serializer_class = AdminTeamPortfolioSerializer
    permission_classes = [HasAdminPermission]
    required_permission = "cms.manage"
    queryset = TeamPortfolio.objects.all()
    pagination_class = None

    def get_queryset(self):
        return selectors.list_admin_portfolio(self.request.query_params)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = services.create_portfolio(
            actor=request.user,
            data=dict(serializer.validated_data),
            request=request,
        )
        return Response(
            self.get_serializer(item).data,
            status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        item = services.update_portfolio(
            actor=request.user,
            item=instance,
            data=dict(serializer.validated_data),
            request=request,
        )
        return Response(self.get_serializer(item).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        services.delete_portfolio(
            actor=request.user, item=instance, request=request
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema_view(
    list=extend_schema(tags=["Admin - CMS"], responses=AdminTeamServiceSerializer(many=True)),
    retrieve=extend_schema(tags=["Admin - CMS"], responses=AdminTeamServiceSerializer),
    create=extend_schema(tags=["Admin - CMS"], responses={201: AdminTeamServiceSerializer}),
    update=extend_schema(tags=["Admin - CMS"], responses=AdminTeamServiceSerializer),
    partial_update=extend_schema(tags=["Admin - CMS"], responses=AdminTeamServiceSerializer),
    destroy=extend_schema(tags=["Admin - CMS"], responses={204: None}),
)
class AdminTeamServiceViewSet(ModelViewSet):
    serializer_class = AdminTeamServiceSerializer
    permission_classes = [HasAdminPermission]
    required_permission = "cms.manage"
    queryset = TeamService.objects.all()
    pagination_class = None

    def get_queryset(self):
        return selectors.list_admin_services()

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = services.create_service(
            actor=request.user,
            data=dict(serializer.validated_data),
            request=request,
        )
        return Response(
            self.get_serializer(item).data,
            status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        item = services.update_service(
            actor=request.user,
            item=instance,
            data=dict(serializer.validated_data),
            request=request,
        )
        return Response(self.get_serializer(item).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        services.delete_service(
            actor=request.user, item=instance, request=request
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminTeamServiceLeadViewSet(ViewSet):
    permission_classes = [HasAdminPermission]
    required_permission = "cms.manage"
    serializer_class = AdminTeamServiceLeadSerializer
    queryset = TeamServiceLead.objects.all()
    pagination_class = None

    @extend_schema(
        tags=["Admin - CMS"],
        parameters=[
            OpenApiParameter("status", str, OpenApiParameter.QUERY),
            OpenApiParameter("search", str, OpenApiParameter.QUERY),
        ],
        responses=AdminTeamServiceLeadSerializer(many=True),
    )
    def list(self, request):
        leads = selectors.list_admin_leads(request.query_params)
        return Response(AdminTeamServiceLeadSerializer(leads, many=True).data)

    @extend_schema(
        tags=["Admin - CMS"], responses=AdminTeamServiceLeadSerializer
    )
    def retrieve(self, request, pk=None):
        lead = selectors.get_admin_lead(pk)
        return Response(AdminTeamServiceLeadSerializer(lead).data)

    @extend_schema(
        tags=["Admin - CMS"],
        request=AdminTeamLeadStatusSerializer,
        responses=AdminTeamServiceLeadSerializer,
    )
    def partial_update(self, request, pk=None):
        lead = selectors.get_admin_lead(pk)
        serializer = AdminTeamLeadStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.update_team_lead_status(
            actor=request.user,
            lead=lead,
            status=serializer.validated_data["status"],
            request=request,
        )
        lead = selectors.get_admin_lead(pk)
        return Response(AdminTeamServiceLeadSerializer(lead).data)
