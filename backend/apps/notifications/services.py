import logging

from celery import shared_task
from django.db import transaction

from apps.accounts import sms

from .models import Notification

logger = logging.getLogger(__name__)


def create_notification(user, *, title, message, payload=None):
    return Notification.objects.create(
        user=user,
        title=title,
        message=message,
        payload=payload or {},
    )


def dispatch_user_notification(user_id, *, title, message, sms_text=None, payload=None):
    send_notification_task.delay(str(user_id), title, message, sms_text, payload or {})


def mark_notifications_read(user, *, notification_ids=None, mark_all=False):
    queryset = Notification.objects.filter(user=user, is_read=False)
    if not mark_all:
        queryset = queryset.filter(pk__in=notification_ids or [])
    with transaction.atomic():
        updated = queryset.update(is_read=True)
    return updated


@shared_task
def send_notification_task(user_id, title, message, sms_text=None, payload=None):
    from apps.accounts.models import User

    user = User.objects.filter(pk=user_id).first()
    if user is None:
        return None
    notification = create_notification(
        user,
        title=title,
        message=message,
        payload=payload or {},
    )
    if sms_text:
        try:
            sms.get_sms_provider().send_message(user.phone_number, sms_text)
        except Exception:
            logger.exception("Failed to send notification SMS to user %s", user_id)
    return str(notification.id)
