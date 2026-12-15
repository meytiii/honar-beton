from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from . import selectors, services
from .serializers import (
    MarkReadResponseSerializer,
    MarkReadSerializer,
    NotificationListSerializer,
    NotificationSerializer,
)


class NotificationListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Notifications"],
        responses=NotificationListSerializer,
    )
    def get(self, request):
        results = selectors.list_user_notifications(request.user)
        return Response(
            {
                "unread_count": selectors.unread_count(request.user),
                "results": NotificationSerializer(results, many=True).data,
            }
        )


class NotificationMarkReadView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Notifications"],
        request=MarkReadSerializer,
        responses=MarkReadResponseSerializer,
    )
    def post(self, request):
        serializer = MarkReadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = services.mark_notifications_read(
            request.user,
            notification_ids=serializer.validated_data.get("notification_ids"),
            mark_all=serializer.validated_data.get("mark_all", False),
        )
        return Response(
            {
                "updated": updated,
                "unread_count": selectors.unread_count(request.user),
            }
        )
