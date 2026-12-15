from rest_framework import serializers

from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "title", "message", "payload", "is_read", "created_at"]
        read_only_fields = fields


class NotificationListSerializer(serializers.Serializer):
    unread_count = serializers.IntegerField()
    results = NotificationSerializer(many=True)


class MarkReadSerializer(serializers.Serializer):
    notification_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False,
        allow_empty=True,
    )
    mark_all = serializers.BooleanField(required=False, default=False)

    def validate(self, attrs):
        if not attrs.get("mark_all") and not attrs.get("notification_ids"):
            raise serializers.ValidationError(
                {
                    "non_field_errors": [
                        "شناسه اعلان‌ها یا گزینه mark_all الزامی است."
                    ]
                }
            )
        return attrs


class MarkReadResponseSerializer(serializers.Serializer):
    updated = serializers.IntegerField()
    unread_count = serializers.IntegerField()
