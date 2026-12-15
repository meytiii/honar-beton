from django.db.models import Prefetch, Q

from apps.core.exceptions import NotFoundError, ValidationError

from .models import QuoteRequest, QuoteRequestItem


def _quote_queryset():
    return QuoteRequest.objects.select_related("user").prefetch_related(
        Prefetch(
            "items",
            queryset=QuoteRequestItem.objects.select_related(
                "variant__product", "quote_request"
            ).order_by("created_at", "id"),
        )
    )


def list_user_quote_requests(user):
    return _quote_queryset().filter(user=user).order_by("-created_at", "id")


def get_user_quote_request(user, quote_id):
    quote_request = _quote_queryset().filter(user=user, pk=quote_id).first()
    if quote_request is None:
        raise NotFoundError(detail="درخواست استعلام مورد نظر یافت نشد.")
    return quote_request


def list_admin_quote_requests(params):
    queryset = _quote_queryset()
    status_value = (params.get("status") or "").strip().upper()
    if status_value:
        if status_value not in QuoteRequest.Status.values:
            message = "وضعیت استعلام نامعتبر است."
            raise ValidationError(detail=message, details={"status": [message]})
        queryset = queryset.filter(status=status_value)
    search = (params.get("search") or params.get("tracking_code") or "").strip()
    if search:
        queryset = queryset.filter(
            Q(tracking_code__icontains=search)
            | Q(user__phone_number__icontains=search)
            | Q(user__full_name__icontains=search)
        )
    return queryset.order_by("-created_at", "id")


def get_admin_quote_request(quote_id):
    quote_request = _quote_queryset().filter(pk=quote_id).first()
    if quote_request is None:
        raise NotFoundError(detail="درخواست استعلام مورد نظر یافت نشد.")
    return quote_request
