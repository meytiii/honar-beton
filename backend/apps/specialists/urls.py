from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter()
router.register(
    "admin/specialists", views.AdminSpecialistViewSet, basename="admin-specialist"
)

category_collection = views.AdminSpecialistCategoryViewSet.as_view(
    {"get": "list", "post": "create"}
)
category_detail = views.AdminSpecialistCategoryViewSet.as_view(
    {
        "get": "retrieve",
        "put": "update",
        "patch": "partial_update",
        "delete": "destroy",
    }
)
portfolio_collection = views.AdminSpecialistPortfolioViewSet.as_view(
    {"get": "list", "post": "create"}
)
portfolio_detail = views.AdminSpecialistPortfolioViewSet.as_view(
    {
        "get": "retrieve",
        "put": "update",
        "patch": "partial_update",
        "delete": "destroy",
    }
)
request_list = views.AdminSpecialistRequestViewSet.as_view({"get": "list"})
request_detail = views.AdminSpecialistRequestViewSet.as_view({"get": "retrieve"})

urlpatterns = [
    path(
        "specialists/categories/",
        views.PublicSpecialistCategoryTreeView.as_view(),
        name="specialist-category-tree",
    ),
    path(
        "specialists/requests/upload-attachment/",
        views.ProjectRequestUploadAttachmentView.as_view(),
        name="specialist-request-upload-attachment",
    ),
    path(
        "specialists/requests/",
        views.ProjectRequestListCreateView.as_view(),
        name="specialist-request-list-create",
    ),
    path(
        "specialists/requests/<uuid:request_id>/",
        views.ProjectRequestDetailView.as_view(),
        name="specialist-request-detail",
    ),
    path(
        "specialists/requests/<uuid:request_id>/decide/",
        views.ProjectRequestDecideView.as_view(),
        name="specialist-request-decide",
    ),
    path(
        "specialists/",
        views.PublicSpecialistListView.as_view(),
        name="specialist-list",
    ),
    path(
        "specialists/<slug:slug>/",
        views.PublicSpecialistDetailView.as_view(),
        name="specialist-detail",
    ),
    path(
        "admin/specialists/categories/",
        category_collection,
        name="admin-specialist-category-list",
    ),
    path(
        "admin/specialists/categories/<uuid:pk>/",
        category_detail,
        name="admin-specialist-category-detail",
    ),
    path(
        "admin/specialists/requests/",
        request_list,
        name="admin-specialist-request-list",
    ),
    path(
        "admin/specialists/requests/<uuid:pk>/",
        request_detail,
        name="admin-specialist-request-detail",
    ),
    path(
        "admin/specialists/requests/<uuid:request_id>/proposal/",
        views.AdminSpecialistProposalView.as_view(),
        name="admin-specialist-request-proposal",
    ),
    path(
        "admin/specialists/requests/<uuid:request_id>/status/",
        views.AdminSpecialistRequestStatusView.as_view(),
        name="admin-specialist-request-status",
    ),
    path(
        "admin/specialists/<uuid:specialist_id>/portfolio/",
        portfolio_collection,
        name="admin-specialist-portfolio-list",
    ),
    path(
        "admin/specialists/<uuid:specialist_id>/portfolio/<uuid:pk>/",
        portfolio_detail,
        name="admin-specialist-portfolio-detail",
    ),
    path(
        "admin/system-settings/",
        views.AdminSystemSettingsView.as_view(),
        name="admin-system-settings",
    ),
    *router.urls,
]
