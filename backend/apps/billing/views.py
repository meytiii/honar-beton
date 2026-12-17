from django.conf import settings
from django.http import HttpResponseRedirect
from django.urls import reverse
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import HasAdminPermission
from apps.core.idempotency import IDEMPOTENCY_KEY_HEADER, run_idempotent
from apps.orders import selectors as order_selectors

from . import services
from .contract import render_contract
from .models import PaymentRecord
from .serializers import (
    AdminManualPaymentCreateSerializer,
    AdminPaymentStatusUpdateSerializer,
    ContractPreviewSerializer,
    ContractResponseSerializer,
    ContractSnapshotSerializer,
    DepositInitiationResponseSerializer,
    FinancialOverviewSerializer,
    GatewayCallbackResponseSerializer,
    PaymentHistorySerializer,
    PaymentReceiptUrlSerializer,
    PaymentRecordSerializer,
)


class ContractPreviewView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Contracts"], responses=ContractPreviewSerializer)
    def get(self, request, order_number):
        order = order_selectors.get_user_order(request.user, order_number)
        data, html = render_contract(order)
        return Response(
            ContractPreviewSerializer(
                {"order_number": order.order_number, "html": html, "contract_data": data}
            ).data
        )


class ContractAcceptView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Contracts"],
        request=None,
        parameters=[IDEMPOTENCY_KEY_HEADER],
        responses={201: ContractSnapshotSerializer},
    )
    def post(self, request, order_number):
        def action():
            contract = services.accept_contract(
                user=request.user, order_number=order_number, request=request
            )
            return Response(
                ContractSnapshotSerializer(contract).data,
                status=status.HTTP_201_CREATED,
            )

        return run_idempotent(request, action)


class ContractView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Contracts"],
        parameters=[
            OpenApiParameter(
                "export",
                bool,
                OpenApiParameter.QUERY,
                description="If true, stores the accepted contract in private storage and returns a signed URL.",
            )
        ],
        responses=ContractResponseSerializer,
    )
    def get(self, request, order_number):
        contract = services.get_user_contract(
            user=request.user, order_number=order_number
        )
        export_url = None
        export_expires_in = None
        export_flag = str(request.query_params.get("export", "")).strip().lower()
        if export_flag in ("1", "true", "yes"):
            exported = services.export_contract_url(contract)
            export_url = exported["url"]
            export_expires_in = exported["expires_in"]
        payload = {
            "contract": ContractSnapshotSerializer(contract).data,
            "export_url": export_url,
            "export_expires_in": export_expires_in,
        }
        return Response(ContractResponseSerializer(payload).data)


class DepositInitiateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Payments"],
        request=None,
        parameters=[IDEMPOTENCY_KEY_HEADER],
        responses={
            200: DepositInitiationResponseSerializer,
            201: DepositInitiationResponseSerializer,
        },
    )
    def post(self, request, order_number):
        def action():
            callback_url = settings.ZARINPAL_CALLBACK_URL or request.build_absolute_uri(
                reverse("payment-gateway-callback")
            )
            outcome = services.initiate_deposit_payment(
                user=request.user,
                order_number=order_number,
                callback_url=callback_url,
                request=request,
            )
            payment = outcome["payment"]
            body = {
                "payment_id": str(payment.id),
                "order_number": order_number,
                "amount": payment.amount,
                "status": payment.status,
                "gateway_name": payment.gateway_name or "",
                "authority": payment.gateway_authority or "",
                "redirect_url": outcome["redirect_url"],
                "created": outcome["created"],
            }
            response_status = (
                status.HTTP_201_CREATED if outcome["created"] else status.HTTP_200_OK
            )
            return Response(
                DepositInitiationResponseSerializer(body).data,
                status=response_status,
            )

        return run_idempotent(request, action)


def _callback_param(request, *names):
    for name in names:
        if name in request.query_params:
            return request.query_params.get(name)
    data = request.data if isinstance(request.data, dict) else {}
    for name in names:
        if name in data:
            return data[name]
    return None


class GatewayCallbackView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    callback_parameters = [
        OpenApiParameter("Authority", str, OpenApiParameter.QUERY),
        OpenApiParameter("Status", str, OpenApiParameter.QUERY),
        OpenApiParameter("status", str, OpenApiParameter.QUERY),
    ]

    @extend_schema(
        tags=["Payments"],
        parameters=callback_parameters,
        responses={
            200: GatewayCallbackResponseSerializer,
            302: OpenApiResponse(
                description=(
                    "Redirect to the frontend order page when "
                    "PAYMENT_CALLBACK_FRONTEND_URL is configured for GET callbacks."
                )
            ),
        },
    )
    def get(self, request):
        return self._handle(request)

    @extend_schema(
        tags=["Payments"],
        request=None,
        parameters=callback_parameters,
        responses=GatewayCallbackResponseSerializer,
    )
    def post(self, request):
        return self._handle(request)

    def _handle(self, request):
        authority = _callback_param(request, "Authority", "authority")
        gateway_status = _callback_param(request, "Status", "status")
        result = services.handle_gateway_callback(
            authority=authority, status=gateway_status, request=request
        )
        frontend_base = str(
            getattr(settings, "PAYMENT_CALLBACK_FRONTEND_URL", "") or ""
        ).strip().rstrip("/")
        if request.method == "GET" and frontend_base and result.get("order_number"):
            outcome = "success" if result.get("success") else "failed"
            return HttpResponseRedirect(
                f"{frontend_base}/account/orders/{result['order_number']}"
                f"?payment={outcome}"
            )
        return Response(GatewayCallbackResponseSerializer(result).data)


class PaymentHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Payments"], responses=PaymentHistorySerializer)
    def get(self, request, order_number):
        order = order_selectors.get_user_order(request.user, order_number)
        payments = list(
            PaymentRecord.objects.select_related("order")
            .filter(order=order)
            .order_by("created_at", "id")
        )
        payload = {
            "order_number": order.order_number,
            "status": order.status,
            "items_subtotal": order.items_subtotal,
            "shipping_cost": order.shipping_cost,
            "total_amount": order.total_amount,
            "deposit_amount": order.deposit_amount,
            "paid_amount": order.paid_amount,
            "remaining_balance": order.remaining_balance,
            "payments": payments,
        }
        return Response(PaymentHistorySerializer(payload).data)


class PaymentReceiptUrlView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Payments"], responses=PaymentReceiptUrlSerializer)
    def get(self, request, payment_id):
        payload = services.issue_payment_receipt_url(
            user=request.user, payment_id=payment_id
        )
        return Response(PaymentReceiptUrlSerializer(payload).data)


class AdminManualPaymentView(APIView):
    permission_classes = [HasAdminPermission]
    required_permission = "payments.record_manual"
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    @extend_schema(
        tags=["Admin - Payments"],
        request=AdminManualPaymentCreateSerializer,
        responses={201: PaymentRecordSerializer},
    )
    def post(self, request, order_number):
        order = order_selectors.get_admin_order(order_number)
        serializer = AdminManualPaymentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        payment = services.record_manual_payment(
            actor=request.user,
            order=order,
            payment_type=data["payment_type"],
            amount=data["amount"],
            paid_at=data.get("paid_at"),
            reference_number=data.get("reference_number"),
            check_due_date=data.get("check_due_date"),
            status=data.get("status"),
            notes=data.get("notes"),
            attachment=data.get("attachment"),
            request=request,
        )
        payment = PaymentRecord.objects.select_related("order").get(pk=payment.pk)
        return Response(
            PaymentRecordSerializer(payment).data,
            status=status.HTTP_201_CREATED,
        )


class AdminPaymentStatusView(APIView):
    permission_classes = [HasAdminPermission]
    required_permission = "payments.update_status"

    @extend_schema(
        tags=["Admin - Payments"],
        request=AdminPaymentStatusUpdateSerializer,
        responses=PaymentRecordSerializer,
    )
    def patch(self, request, payment_id):
        serializer = AdminPaymentStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payment = services.update_payment_status(
            actor=request.user,
            payment_id=payment_id,
            status=serializer.validated_data["status"],
            request=request,
        )
        payment = PaymentRecord.objects.select_related("order").get(pk=payment.pk)
        return Response(PaymentRecordSerializer(payment).data)


class AdminFinancialOverviewView(APIView):
    permission_classes = [HasAdminPermission]
    required_permission = "orders.view"

    @extend_schema(tags=["Admin - Payments"], responses=FinancialOverviewSerializer)
    def get(self, request):
        overview = services.build_financial_overview()
        return Response(FinancialOverviewSerializer(overview).data)
