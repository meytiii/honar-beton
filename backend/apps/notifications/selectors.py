from .models import Notification


def list_user_notifications(user):
    return Notification.objects.filter(user=user).order_by("-created_at", "id")


def unread_count(user):
    return Notification.objects.filter(user=user, is_read=False).count()

