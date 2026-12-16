from django.db.models import Prefetch, Q

from apps.core.exceptions import NotFoundError, ValidationError

from .models import Order, OrderItem, OrderRevisionLog


def _order_detail_queryset():
    return Order.objects.select_related("user", "contract").prefetch_related(
        "payments",
        Prefetch(
            "items",
            queryset=OrderItem.objects.select_related("variant__product").order_by(
                "created_at", "id"
            ),
        ),
        Prefetch(
            "revision_logs",
            queryset=OrderRevisionLog.objects.select_related("edited_by").order_by(
                "-created_at", "id"
            ),
        ),
    )


def list_user_orders(user):
    return Order.objects.filter(user=user).order_by("-created_at", "id")


def get_user_order(user, order_number):
    order = (
        _order_detail_queryset()
        .filter(user=user, order_number=order_number)
        .first()
    )
    if order is None:
        raise NotFoundError(detail="سفارش مورد نظر یافت نشد.")
    return order


def list_admin_orders(params):
    queryset = _order_detail_queryset()
    status_value = (params.get("status") or "").strip().upper()
    if status_value:
        if status_value not in Order.Status.values:
            message = "وضعیت سفارش نامعتبر است."
            raise ValidationError(detail=message, details={"status": [message]})
        queryset = queryset.filter(status=status_value)
    search = (params.get("search") or params.get("order_number") or "").strip()
    if search:
        queryset = queryset.filter(
            Q(order_number__icontains=search)
            | Q(user__phone_number__icontains=search)
            | Q(user__full_name__icontains=search)
            | Q(items__sku_snapshot__icontains=search)
        ).distinct()
    return queryset.order_by("-created_at", "id")


def get_admin_order(order_number):
    order = _order_detail_queryset().filter(order_number=order_number).first()
    if order is None:
        raise NotFoundError(detail="سفارش مورد نظر یافت نشد.")
    return order
