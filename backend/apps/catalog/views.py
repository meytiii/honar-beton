from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet, ReadOnlyModelViewSet

from apps.accounts.permissions import HasAdminPermission
from apps.core.pagination import StandardPageNumberPagination

from . import selectors, services
from .models import Category, CategoryAttribute, ImportJob, Product, ProductVariant
from .serializers import (
    AdminCategoryAttributeSerializer,
    AdminCategorySerializer,
    AdminProductCreateSerializer,
    AdminProductSerializer,
    AdminProductVariantSerializer,
    AdminProductWriteSerializer,
    AdminVariantWriteSerializer,
    CategoryFilterSerializer,
    CategoryTreeSerializer,
    ImportJobSerializer,
    ImportUploadSerializer,
    PaginatedPublicProductSerializer,
    PublicProductSerializer,
)

XLSX_CONTENT_TYPE = (
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)


def _xlsx_response(content, filename):
    response = HttpResponse(content, content_type=XLSX_CONTENT_TYPE)
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


class PublicCategoryTreeView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Catalog"],
        responses=CategoryTreeSerializer(many=True),
    )
    def get(self, request):
        categories = selectors.category_tree()
        return Response(CategoryTreeSerializer(categories, many=True).data)


class PublicCategoryFiltersView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Catalog"],
        responses=CategoryFilterSerializer(many=True),
    )
    def get(self, request, slug):
        filters = selectors.category_filters(slug)
        return Response(CategoryFilterSerializer(filters, many=True).data)


class PublicProductListView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Catalog"],
        parameters=[
            OpenApiParameter("category", str, OpenApiParameter.QUERY),
            OpenApiParameter("search", str, OpenApiParameter.QUERY),
            OpenApiParameter(
                "pricing_type",
                str,
                OpenApiParameter.QUERY,
                enum=["FIXED", "QUOTE"],
            ),
        ],
        responses=PaginatedPublicProductSerializer,
    )
    def get(self, request):
        queryset = selectors.list_public_products(request.query_params)
        paginator = StandardPageNumberPagination()
        page = paginator.paginate_queryset(queryset, request)
        serializer = PublicProductSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class PublicProductDetailView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        tags=["Catalog"],
        responses=PublicProductSerializer,
    )
    def get(self, request, slug):
        product = selectors.get_public_product(slug)
        return Response(PublicProductSerializer(product).data)


@extend_schema_view(
    list=extend_schema(tags=["Admin - Catalog"]),
    retrieve=extend_schema(tags=["Admin - Catalog"]),
    create=extend_schema(tags=["Admin - Catalog"]),
    update=extend_schema(tags=["Admin - Catalog"]),
    partial_update=extend_schema(tags=["Admin - Catalog"]),
    destroy=extend_schema(tags=["Admin - Catalog"], responses={204: None}),
)
class AdminCategoryViewSet(ModelViewSet):
    serializer_class = AdminCategorySerializer
    permission_classes = [HasAdminPermission]
    required_permission = "catalog.manage"
    queryset = Category.objects.all().order_by("sort_order", "name")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        category = services.create_category(
            actor=request.user,
            name=data["name"],
            slug=data.get("slug") or None,
            parent=data.get("parent"),
            sort_order=data.get("sort_order", 0),
            is_active=data.get("is_active", True),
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
        category = services.update_category(
            actor=request.user,
            category=instance,
            validated_data=serializer.validated_data,
            request=request,
        )
        return Response(self.get_serializer(category).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        services.delete_category(actor=request.user, category=instance, request=request)
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema_view(
    list=extend_schema(tags=["Admin - Catalog"]),
    retrieve=extend_schema(tags=["Admin - Catalog"]),
    create=extend_schema(tags=["Admin - Catalog"]),
    update=extend_schema(tags=["Admin - Catalog"]),
    partial_update=extend_schema(tags=["Admin - Catalog"]),
    destroy=extend_schema(tags=["Admin - Catalog"], responses={204: None}),
)
class AdminCategoryAttributeViewSet(ModelViewSet):
    serializer_class = AdminCategoryAttributeSerializer
    permission_classes = [HasAdminPermission]
    required_permission = "catalog.manage"

    def get_category(self):
        return get_object_or_404(Category, pk=self.kwargs["category_id"])

    def get_queryset(self):
        self.get_category()
        return CategoryAttribute.objects.filter(
            category_id=self.kwargs["category_id"]
        ).select_related("category")

    def create(self, request, *args, **kwargs):
        category = self.get_category()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        attribute = services.create_attribute(
            actor=request.user,
            category=category,
            validated_data=serializer.validated_data,
            request=request,
        )
        return Response(
            self.get_serializer(attribute).data,
            status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        attribute = services.update_attribute(
            actor=request.user,
            attribute=instance,
            validated_data=serializer.validated_data,
            request=request,
        )
        return Response(self.get_serializer(attribute).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        services.delete_attribute(
            actor=request.user, attribute=instance, request=request
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema_view(
    list=extend_schema(
        tags=["Admin - Catalog"], responses=AdminProductSerializer(many=True)
    ),
    retrieve=extend_schema(tags=["Admin - Catalog"], responses=AdminProductSerializer),
    create=extend_schema(
        tags=["Admin - Catalog"],
        request=AdminProductCreateSerializer,
        responses={201: AdminProductSerializer},
    ),
    update=extend_schema(
        tags=["Admin - Catalog"],
        request=AdminProductWriteSerializer,
        responses=AdminProductSerializer,
    ),
    partial_update=extend_schema(
        tags=["Admin - Catalog"],
        request=AdminProductWriteSerializer,
        responses=AdminProductSerializer,
    ),
    destroy=extend_schema(tags=["Admin - Catalog"], responses={204: None}),
)
class AdminProductViewSet(ModelViewSet):
    permission_classes = [HasAdminPermission]
    required_permission = "catalog.manage"
    queryset = (
        Product.objects.select_related("category")
        .prefetch_related("media", "variants")
        .order_by("-created_at", "id")
    )

    def get_serializer_class(self):
        if self.action == "create":
            return AdminProductCreateSerializer
        if self.action in ("update", "partial_update"):
            return AdminProductWriteSerializer
        return AdminProductSerializer

    def create(self, request, *args, **kwargs):
        serializer = AdminProductCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        product = services.create_product(
            actor=request.user,
            validated_data=serializer.validated_data,
            request=request,
        )
        return Response(
            AdminProductSerializer(product).data,
            status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = AdminProductWriteSerializer(
            instance, data=request.data, partial=partial
        )
        serializer.is_valid(raise_exception=True)
        product = services.update_product(
            actor=request.user,
            product=instance,
            validated_data=serializer.validated_data,
            request=request,
        )
        return Response(AdminProductSerializer(product).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        services.delete_product(actor=request.user, product=instance, request=request)
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema_view(
    list=extend_schema(
        tags=["Admin - Catalog"], responses=AdminProductVariantSerializer(many=True)
    ),
    retrieve=extend_schema(
        tags=["Admin - Catalog"], responses=AdminProductVariantSerializer
    ),
    create=extend_schema(
        tags=["Admin - Catalog"],
        request=AdminVariantWriteSerializer,
        responses={201: AdminProductVariantSerializer},
    ),
    update=extend_schema(
        tags=["Admin - Catalog"],
        request=AdminVariantWriteSerializer,
        responses=AdminProductVariantSerializer,
    ),
    partial_update=extend_schema(
        tags=["Admin - Catalog"],
        request=AdminVariantWriteSerializer,
        responses=AdminProductVariantSerializer,
    ),
    destroy=extend_schema(tags=["Admin - Catalog"], responses={204: None}),
)
class AdminProductVariantViewSet(ModelViewSet):
    serializer_class = AdminProductVariantSerializer
    permission_classes = [HasAdminPermission]
    required_permission = "catalog.manage"

    def get_product(self):
        return get_object_or_404(Product, pk=self.kwargs["product_id"])

    def get_queryset(self):
        self.get_product()
        return ProductVariant.objects.filter(
            product_id=self.kwargs["product_id"]
        ).select_related("product")

    def create(self, request, *args, **kwargs):
        product = self.get_product()
        serializer = AdminVariantWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        variant = services.create_variant(
            actor=request.user,
            product=product,
            validated_data=serializer.validated_data,
            request=request,
        )
        return Response(
            AdminProductVariantSerializer(variant).data,
            status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = AdminVariantWriteSerializer(
            instance, data=request.data, partial=partial
        )
        serializer.is_valid(raise_exception=True)
        variant = services.update_variant(
            actor=request.user,
            variant=instance,
            validated_data=serializer.validated_data,
            request=request,
        )
        return Response(AdminProductVariantSerializer(variant).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        services.delete_variant(
            actor=request.user, variant=instance, request=request
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema_view(
    list=extend_schema(tags=["Admin - Catalog"], responses=ImportJobSerializer(many=True)),
    retrieve=extend_schema(tags=["Admin - Catalog"], responses=ImportJobSerializer),
)
class AdminImportJobViewSet(ReadOnlyModelViewSet):
    serializer_class = ImportJobSerializer
    permission_classes = [HasAdminPermission]
    required_permission = "catalog.manage"
    queryset = ImportJob.objects.select_related("category", "uploaded_by").all()


class ImportTemplateView(APIView):
    permission_classes = [HasAdminPermission]
    required_permission = "catalog.manage"

    @extend_schema(
        tags=["Admin - Catalog"],
        responses={(200, XLSX_CONTENT_TYPE): OpenApiTypes.BINARY},
    )
    def get(self, request, category_id):
        category = get_object_or_404(Category, pk=category_id)
        content = services.render_import_template(category)
        return _xlsx_response(content, f"template-{category.slug}.xlsx")


class ImportPreviewView(APIView):
    permission_classes = [HasAdminPermission]
    required_permission = "catalog.manage"
    parser_classes = [MultiPartParser, FormParser]

    @extend_schema(
        tags=["Admin - Catalog"],
        request=ImportUploadSerializer,
        responses={200: ImportJobSerializer, 202: ImportJobSerializer},
    )
    def post(self, request, category_id):
        category = get_object_or_404(Category, pk=category_id)
        serializer = ImportUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        upload = serializer.validated_data["file"]
        job = services.create_import_job(
            category=category,
            uploaded_by=request.user,
            filename=upload.name,
            content=upload.read(),
            request=request,
        )
        response_status = (
            status.HTTP_202_ACCEPTED
            if job.status
            in (
                ImportJob.Status.PENDING,
                ImportJob.Status.VALIDATING,
                ImportJob.Status.PROCESSING,
            )
            else status.HTTP_200_OK
        )
        return Response(ImportJobSerializer(job).data, status=response_status)


class ImportCommitView(APIView):
    permission_classes = [HasAdminPermission]
    required_permission = "catalog.manage"

    @extend_schema(
        tags=["Admin - Catalog"],
        request=None,
        responses={200: ImportJobSerializer, 202: ImportJobSerializer},
    )
    def post(self, request, job_id):
        job = get_object_or_404(ImportJob, pk=job_id)
        job = services.commit_import_job(job=job, actor=request.user, request=request)
        response_status = (
            status.HTTP_202_ACCEPTED
            if job.status == ImportJob.Status.PROCESSING
            else status.HTTP_200_OK
        )
        return Response(ImportJobSerializer(job).data, status=response_status)


class ExportProductsView(APIView):
    permission_classes = [HasAdminPermission]
    required_permission = "catalog.manage"

    @extend_schema(
        tags=["Admin - Catalog"],
        parameters=[
            OpenApiParameter("search", str, OpenApiParameter.QUERY),
            OpenApiParameter("is_active", bool, OpenApiParameter.QUERY),
            OpenApiParameter(
                "pricing_type",
                str,
                OpenApiParameter.QUERY,
                enum=["FIXED", "QUOTE"],
            ),
        ],
        responses={(200, XLSX_CONTENT_TYPE): OpenApiTypes.BINARY},
    )
    def get(self, request, category_id):
        category = get_object_or_404(Category, pk=category_id)
        content = services.export_products_xlsx(category, request.query_params)
        return _xlsx_response(content, f"export-{category.slug}.xlsx")
