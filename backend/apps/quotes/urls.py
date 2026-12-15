from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter()
router.register("admin/quotes", views.AdminQuoteViewSet, basename="admin-quote")

urlpatterns = [
    path("quotes/", views.QuoteListCreateView.as_view(), name="quote-list-create"),
    path("quotes/<uuid:quote_id>/", views.QuoteDetailView.as_view(), name="quote-detail"),
    path(
        "quotes/<uuid:quote_id>/items/<uuid:item_id>/decide/",
        views.QuoteItemDecideView.as_view(),
        name="quote-item-decide",
    ),
    path(
        "admin/quotes/<uuid:quote_id>/items/<uuid:item_id>/",
        views.AdminQuoteItemRespondView.as_view(),
        name="admin-quote-item-respond",
    ),
    *router.urls,
]
