from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ReadOnlyModelViewSet

from apps.accounts.permissions import HasAdminPermission
from apps.core.idempotency import IDEMPOTENCY_KEY_HEADER, run_idempotent

from . import selectors, services
from .models import Order
from .serializers import (
    AdminOrderSetShippingSerializer,
    AdminOrderStatusSerializer,
    CartItemAddSerializer,
    CartItemMutationResponseSerializer,
    CartItemQuantityUpdateSerializer,
    CartItemSerializer,
    CartResponseSerializer,
    OrderCreateSerializer,
    OrderDetailSerializer,
    OrderListSerializer,
    OrderRevisionRequestSerializer,
)


def _cart_mutation_response(item, was_rounded):
    return Response(
        {
            "item": CartItemSerializer(item).data,
            "was_rounded": was_rounded,
            "effective_quantity": f"{item.effective_quantity:.3f}",
        }
    )


class CartView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Cart"], responses=CartResponseSerializer)
    def get(self, request):
        state = services.get_cart_state(request.user)
        return Response(
            {
                "items": CartItemSerializer(state["items"], many=True).data,
                "price_updated": state["price_updated"],
                "updated_items": state["updated_items"],
                "can_checkout": state["can_checkout"],
                "checkout_blockers": state["checkout_blockers"],
                "items_subtotal": state["items_subtotal"],
            }
        )


class CartItemAddView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Cart"],
        request=CartItemAddSerializer,
        responses={
            200: CartItemMutationResponseSerializer,
            201: CartItemMutationResponseSerializer,
        },
    )
    def post(self, request):
        serializer = CartItemAddSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item, was_rounded, created = services.add_fixed_item(
            user=request.user,
            variant=serializer.validated_data["variant"],
            quantity=serializer.validated_data["quantity"],
            request=request,
        )
        response = _cart_mutation_response(item, was_rounded)
        response.status_code = (
            status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )
        return response


class CartItemDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Cart"],
        request=CartItemQuantityUpdateSerializer,
        responses=CartItemMutationResponseSerializer,
    )
    def patch(self, request, item_id):
        serializer = CartItemQuantityUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item, was_rounded = services.update_cart_item(
            user=request.user,
            item_id=item_id,
            quantity=serializer.validated_data["quantity"],
        )
        return _cart_mutation_response(item, was_rounded)

    @extend_schema(tags=["Cart"], responses={204: None})
    def delete(self, request, item_id):
        services.delete_cart_item(user=request.user, item_id=item_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class OrderListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Orders"], responses=OrderListSerializer(many=True))
    def get(self, request):
        from apps.quotes import services as quote_services

        quote_services.expire_overdue_quote_items(user_id=request.user.id)
        orders = selectors.list_user_orders(request.user)
        return Response(OrderListSerializer(orders, many=True).data)

    @extend_schema(
        tags=["Orders"],
        request=OrderCreateSerializer,
        parameters=[IDEMPOTENCY_KEY_HEADER],
        responses={201: OrderDetailSerializer},
    )
    def post(self, request):
        def action():
            serializer = OrderCreateSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            order = services.create_order(
                user=request.user,
                shipping_method=serializer.validated_data["shipping_method"],
                shipping_address=serializer.validated_data.get("shipping_address"),
                request=request,
            )
            order = selectors.get_user_order(request.user, order.order_number)
            return Response(
                OrderDetailSerializer(order).data,
                status=status.HTTP_201_CREATED,
            )

        return run_idempotent(request, action)


class OrderDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["Orders"], responses=OrderDetailSerializer)
    def get(self, request, order_number):
        from apps.quotes import services as quote_services

        quote_services.expire_overdue_quote_items(user_id=request.user.id)
        order = selectors.get_user_order(request.user, order_number)
        return Response(OrderDetailSerializer(order).data)


class RemoveExpiredOrderItemView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Orders"], request=None, responses=OrderDetailSerializer
    )
    def post(self, request, order_number, item_id):
        order = services.remove_expired_order_item(
            user=request.user,
            order_number=order_number,
            item_id=item_id,
        )
        order = selectors.get_user_order(request.user, order.order_number)
        return Response(OrderDetailSerializer(order).data)


@extend_schema_view(
    list=extend_schema(
        tags=["Admin - Orders"],
        parameters=[
            OpenApiParameter("status", str, OpenApiParameter.QUERY),
            OpenApiParameter("search", str, OpenApiParameter.QUERY),
        ],
        responses=OrderListSerializer(many=True),
    ),
    retrieve=extend_schema(tags=["Admin - Orders"], responses=OrderDetailSerializer),
)
class AdminOrderViewSet(ReadOnlyModelViewSet):
    permission_classes = [HasAdminPermission]
    required_permission = "orders.view"
    lookup_field = "order_number"
    serializer_class = OrderDetailSerializer
    queryset = Order.objects.all()

    def get_serializer_class(self):
        if self.action == "list":
            return OrderListSerializer
        return OrderDetailSerializer

    def get_queryset(self):
        from apps.quotes import services as quote_services

        quote_services.expire_overdue_quote_items()
        return selectors.list_admin_orders(self.request.query_params)


class AdminSetShippingView(APIView):
    permission_classes = [HasAdminPermission]
    required_permission = "orders.set_shipping"

    @extend_schema(
        tags=["Admin - Orders"],
        request=AdminOrderSetShippingSerializer,
        responses=OrderDetailSerializer,
    )
    def post(self, request, order_number):
        order = selectors.get_admin_order(order_number)
        serializer = AdminOrderSetShippingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = services.set_order_shipping(
            actor=request.user,
            order=order,
            shipping_cost=serializer.validated_data["shipping_cost"],
            shipping_note=serializer.validated_data.get("shipping_note"),
            request=request,
        )
        order = selectors.get_admin_order(order.order_number)
        return Response(OrderDetailSerializer(order).data)


class AdminOrderStatusView(APIView):
    permission_classes = [HasAdminPermission]
    required_permission = "orders.change_status"

    @extend_schema(
        tags=["Admin - Orders"],
        request=AdminOrderStatusSerializer,
        responses=OrderDetailSerializer,
    )
    def patch(self, request, order_number):
        order = selectors.get_admin_order(order_number)
        serializer = AdminOrderStatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = services.update_order_status(
            actor=request.user,
            order=order,
            status=serializer.validated_data["status"],
            request=request,
        )
        order = selectors.get_admin_order(order.order_number)
        return Response(OrderDetailSerializer(order).data)


class AdminReviseOrderItemsView(APIView):
    permission_classes = [HasAdminPermission]
    required_permission = "orders.edit_post_deposit"

    @extend_schema(
        tags=["Admin - Orders"],
        request=OrderRevisionRequestSerializer,
        responses=OrderDetailSerializer,
    )
    def post(self, request, order_number):
        order = selectors.get_admin_order(order_number)
        serializer = OrderRevisionRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        order = services.revise_order_items(
            actor=request.user,
            order=order,
            reason=data["reason"],
            item_updates=data.get("items", []),
            add_items=data.get("add_items", []),
            remove_item_ids=data.get("remove_item_ids", []),
            request=request,
        )
        order = selectors.get_admin_order(order.order_number)
        return Response(OrderDetailSerializer(order).data)
