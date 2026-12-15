from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

router = SimpleRouter()
router.register("admin/orders", views.AdminOrderViewSet, basename="admin-order")

urlpatterns = [
    path("cart/", views.CartView.as_view(), name="cart"),
    path("cart/items/", views.CartItemAddView.as_view(), name="cart-item-add"),
    path(
        "cart/items/<uuid:item_id>/",
        views.CartItemDetailView.as_view(),
        name="cart-item-detail",
    ),
    path("orders/", views.OrderListCreateView.as_view(), name="order-list-create"),
    path(
        "orders/<str:order_number>/",
        views.OrderDetailView.as_view(),
        name="order-detail",
    ),
    path(
        "orders/<str:order_number>/items/<uuid:item_id>/remove-expired/",
        views.RemoveExpiredOrderItemView.as_view(),
        name="order-remove-expired-item",
    ),
    path(
        "admin/orders/<str:order_number>/set-shipping/",
        views.AdminSetShippingView.as_view(),
        name="admin-order-set-shipping",
    ),
    path(
        "admin/orders/<str:order_number>/status/",
        views.AdminOrderStatusView.as_view(),
        name="admin-order-status",
    ),
    path(
        "admin/orders/<str:order_number>/revise-items/",
        views.AdminReviseOrderItemsView.as_view(),
        name="admin-order-revise-items",
    ),
    *router.urls,
]
