from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

urlpatterns = [
    path("api/v1/", include("apps.accounts.urls")),
    path("api/v1/", include("apps.catalog.urls")),
    path("api/v1/", include("apps.notifications.urls")),
    path("api/v1/", include("apps.quotes.urls")),
    path("api/v1/", include("apps.orders.urls")),
    path("api/v1/", include("apps.billing.urls")),
    path("api/v1/", include("apps.specialists.urls")),
    path("api/v1/", include("apps.cms.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/schema/swagger-ui/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/schema/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]
