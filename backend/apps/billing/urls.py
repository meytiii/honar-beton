from django.urls import path

from . import views

urlpatterns = [
    path(
        "orders/<str:order_number>/contract-preview/",
        views.ContractPreviewView.as_view(),
        name="order-contract-preview",
    ),
    path(
        "orders/<str:order_number>/accept-contract/",
        views.ContractAcceptView.as_view(),
        name="order-accept-contract",
    ),
    path(
        "orders/<str:order_number>/contract/",
        views.ContractView.as_view(),
        name="order-contract",
    ),
    path(
        "orders/<str:order_number>/pay-deposit/",
        views.DepositInitiateView.as_view(),
        name="order-pay-deposit",
    ),
    path(
        "orders/<str:order_number>/payments/",
        views.PaymentHistoryView.as_view(),
        name="order-payments",
    ),
    path(
        "payments/gateway/callback/",
        views.GatewayCallbackView.as_view(),
        name="payment-gateway-callback",
    ),
    path(
        "payments/<uuid:payment_id>/receipt-url/",
        views.PaymentReceiptUrlView.as_view(),
        name="payment-receipt-url",
    ),
    path(
        "admin/orders/<str:order_number>/payments/manual/",
        views.AdminManualPaymentView.as_view(),
        name="admin-order-manual-payment",
    ),
    path(
        "admin/payments/<uuid:payment_id>/status/",
        views.AdminPaymentStatusView.as_view(),
        name="admin-payment-status",
    ),
    path(
        "admin/billing/overview/",
        views.AdminFinancialOverviewView.as_view(),
        name="admin-billing-overview",
    ),
]
