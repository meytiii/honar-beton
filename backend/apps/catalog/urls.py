from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter()
router.register(
    "admin/catalog/categories",
    views.AdminCategoryViewSet,
    basename="admin-catalog-category",
)
router.register(
    "admin/catalog/products",
    views.AdminProductViewSet,
    basename="admin-catalog-product",
)
router.register(
    "admin/catalog/import-jobs",
    views.AdminImportJobViewSet,
    basename="admin-catalog-import-job",
)

attribute_collection = views.AdminCategoryAttributeViewSet.as_view(
    {"get": "list", "post": "create"}
)
attribute_detail = views.AdminCategoryAttributeViewSet.as_view(
    {
        "get": "retrieve",
        "put": "update",
        "patch": "partial_update",
        "delete": "destroy",
    }
)
variant_collection = views.AdminProductVariantViewSet.as_view(
    {"get": "list", "post": "create"}
)
variant_detail = views.AdminProductVariantViewSet.as_view(
    {
        "get": "retrieve",
        "put": "update",
        "patch": "partial_update",
        "delete": "destroy",
    }
)

urlpatterns = [
    path(
        "catalog/categories/",
        views.PublicCategoryTreeView.as_view(),
        name="catalog-category-tree",
    ),
    path(
        "catalog/categories/<slug:slug>/filters/",
        views.PublicCategoryFiltersView.as_view(),
        name="catalog-category-filters",
    ),
    path(
        "catalog/products/",
        views.PublicProductListView.as_view(),
        name="catalog-product-list",
    ),
    path(
        "catalog/products/<slug:slug>/",
        views.PublicProductDetailView.as_view(),
        name="catalog-product-detail",
    ),
    path(
        "admin/catalog/categories/<uuid:category_id>/attributes/",
        attribute_collection,
        name="admin-category-attribute-list",
    ),
    path(
        "admin/catalog/categories/<uuid:category_id>/attributes/<uuid:pk>/",
        attribute_detail,
        name="admin-category-attribute-detail",
    ),
    path(
        "admin/catalog/categories/<uuid:category_id>/import-template/",
        views.ImportTemplateView.as_view(),
        name="admin-catalog-import-template",
    ),
    path(
        "admin/catalog/categories/<uuid:category_id>/import-preview/",
        views.ImportPreviewView.as_view(),
        name="admin-catalog-import-preview",
    ),
    path(
        "admin/catalog/categories/<uuid:category_id>/export/",
        views.ExportProductsView.as_view(),
        name="admin-catalog-export",
    ),
    path(
        "admin/catalog/products/<uuid:product_id>/variants/",
        variant_collection,
        name="admin-product-variant-list",
    ),
    path(
        "admin/catalog/products/<uuid:product_id>/variants/<uuid:pk>/",
        variant_detail,
        name="admin-product-variant-detail",
    ),
    path(
        "admin/catalog/import-jobs/<uuid:job_id>/commit/",
        views.ImportCommitView.as_view(),
        name="admin-catalog-import-commit",
    ),
    *router.urls,
]
