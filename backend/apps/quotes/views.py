from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ReadOnlyModelViewSet

from apps.accounts.permissions import HasAdminPermission
from apps.core.idempotency import IDEMPOTENCY_KEY_HEADER, run_idempotent

from . import selectors, services
from .models import QuoteRequest, QuoteRequestItem
from .serializers import (
    AdminQuoteRequestSerializer,
    QuoteDecisionSerializer,
    QuoteItemReadSerializer,
    QuoteItemRespondSerializer,
    QuoteRequestSerializer,
    QuoteSubmitSerializer,
)


class QuoteListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Quotes"],
        responses=QuoteRequestSerializer(many=True),
    )
    def get(self, request):
        services.expire_overdue_quote_items(user_id=request.user.id)
        quotes = selectors.list_user_quote_requests(request.user)
        return Response(QuoteRequestSerializer(quotes, many=True).data)

    @extend_schema(
        tags=["Quotes"],
        request=QuoteSubmitSerializer,
        parameters=[IDEMPOTENCY_KEY_HEADER],
        responses={201: QuoteRequestSerializer},
    )
    def post(self, request):
        def action():
            serializer = QuoteSubmitSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            quote_request = services.submit_quote_request(
                user=request.user,
                items=serializer.validated_data["items"],
                customer_note=serializer.validated_data.get("customer_note"),
                request=request,
            )
            quote = selectors.get_user_quote_request(
                request.user, quote_request.id
            )
            return Response(
                QuoteRequestSerializer(quote).data,
                status=status.HTTP_201_CREATED,
            )

        return run_idempotent(request, action)


class QuoteDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Quotes"], responses=QuoteRequestSerializer)
    def get(self, request, quote_id):
        services.expire_overdue_quote_items(user_id=request.user.id)
        quote = selectors.get_user_quote_request(request.user, quote_id)
        return Response(QuoteRequestSerializer(quote).data)


class QuoteItemDecideView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Quotes"],
        request=QuoteDecisionSerializer,
        responses=QuoteItemReadSerializer,
    )
    def post(self, request, quote_id, item_id):
        serializer = QuoteDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = services.decide_quote_item(
            user=request.user,
            quote_request_id=quote_id,
            item_id=item_id,
            decision=serializer.validated_data["decision"],
            request=request,
        )
        item = QuoteRequestItem.objects.select_related(
            "variant__product", "quote_request"
        ).get(pk=item.pk)
        return Response(QuoteItemReadSerializer(item).data)


@extend_schema_view(
    list=extend_schema(
        tags=["Admin - Quotes"], responses=AdminQuoteRequestSerializer(many=True)
    ),
    retrieve=extend_schema(
        tags=["Admin - Quotes"], responses=AdminQuoteRequestSerializer
    ),
)
class AdminQuoteViewSet(ReadOnlyModelViewSet):
    serializer_class = AdminQuoteRequestSerializer
    permission_classes = [HasAdminPermission]
    required_permission = "quotes.respond"
    queryset = QuoteRequest.objects.all()

    def get_queryset(self):
        services.expire_overdue_quote_items()
        return selectors.list_admin_quote_requests(self.request.query_params)


class AdminQuoteItemRespondView(APIView):
    permission_classes = [HasAdminPermission]
    required_permission = "quotes.respond"

    @extend_schema(
        tags=["Admin - Quotes"],
        request=QuoteItemRespondSerializer,
        responses=QuoteItemReadSerializer,
    )
    def patch(self, request, quote_id, item_id):
        serializer = QuoteItemRespondSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = services.respond_quote_item(
            actor=request.user,
            quote_request_id=quote_id,
            item_id=item_id,
            quoted_unit_price=serializer.validated_data["quoted_unit_price"],
            validity_hours=serializer.validated_data.get("validity_hours"),
            admin_note=serializer.validated_data.get("admin_note"),
            request=request,
        )
        item = QuoteRequestItem.objects.select_related(
            "variant__product", "quote_request"
        ).get(pk=item.pk)
        return Response(QuoteItemReadSerializer(item).data)
