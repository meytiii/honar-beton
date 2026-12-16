from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter()
router.register(
    "admin/cms/portfolio",
    views.AdminTeamPortfolioViewSet,
    basename="admin-cms-portfolio",
)
router.register(
    "admin/cms/services",
    views.AdminTeamServiceViewSet,
    basename="admin-cms-service",
)
router.register(
    "admin/cms/leads",
    views.AdminTeamServiceLeadViewSet,
    basename="admin-cms-lead",
)

urlpatterns = [
    path(
        "team/portfolio/",
        views.PublicTeamPortfolioListView.as_view(),
        name="team-portfolio-list",
    ),
    path(
        "team/portfolio/<slug:slug>/",
        views.PublicTeamPortfolioDetailView.as_view(),
        name="team-portfolio-detail",
    ),
    path(
        "team/services/",
        views.PublicTeamServiceListView.as_view(),
        name="team-service-list",
    ),
    path(
        "team/services/<slug:slug>/",
        views.PublicTeamServiceDetailView.as_view(),
        name="team-service-detail",
    ),
    path(
        "team/leads/",
        views.TeamLeadCreateView.as_view(),
        name="team-lead-create",
    ),
    *router.urls,
]
