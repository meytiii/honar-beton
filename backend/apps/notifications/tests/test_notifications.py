import pytest
from rest_framework.test import APIClient

from apps.accounts.sms import SMSDeliveryError
from apps.catalog.tests.helpers import client_for, make_customer
from apps.notifications import services as notification_services
from apps.notifications.models import Notification

pytestmark = pytest.mark.django_db

LIST_URL = "/api/v1/me/notifications/"
MARK_READ_URL = "/api/v1/me/notifications/mark-read/"


def _customer(phone):
    return make_customer(phone)


def test_notifications_require_auth_and_are_owner_scoped():
    from apps.catalog.tests.helpers import make_customer as make

    owner = make("09160000001")
    other = make("09160000002")
    owner_client = client_for(owner)
    other_client = client_for(other)
    assert APIClient().get(LIST_URL).status_code == 401
    assert APIClient().post(MARK_READ_URL, {"mark_all": True}, format="json").status_code == 401

    Notification.objects.create(user=owner, title="اول", message="پیام اول")
    Notification.objects.create(user=owner, title="دوم", message="پیام دوم")

    listing = owner_client.get(LIST_URL)
    assert listing.status_code == 200
    body = listing.json()
    assert body["unread_count"] == 2
    assert len(body["results"]) == 2
    assert body["results"][0]["title"] == "دوم"

    other_listing = other_client.get(LIST_URL).json()
    assert other_listing == {"unread_count": 0, "results": []}


def test_mark_notifications_read_specific_and_all():
    from apps.catalog.tests.helpers import make_customer as make

    owner = make("09160000003")
    other = make("09160000004")
    owner_client = client_for(owner)
    other_client = client_for(other)
    first = Notification.objects.create(user=owner, title="ا", message="1")
    second = Notification.objects.create(user=owner, title="ب", message="2")
    third = Notification.objects.create(user=owner, title="ج", message="3")
    other_note = Notification.objects.create(user=other, title="د", message="4")

    invalid = owner_client.post(MARK_READ_URL, {}, format="json")
    assert invalid.status_code == 400
    assert invalid.json()["error"]["code"] == "VALIDATION_ERROR"

    single = owner_client.post(
        MARK_READ_URL, {"notification_ids": [str(first.id)]}, format="json"
    )
    assert single.status_code == 200
    assert single.json()["updated"] == 1
    assert single.json()["unread_count"] == 2

    foreign = owner_client.post(
        MARK_READ_URL, {"notification_ids": [str(other_note.id)]}, format="json"
    )
    assert foreign.status_code == 200
    assert foreign.json()["updated"] == 0
    other_note.refresh_from_db()
    assert other_note.is_read is False

    remaining = owner_client.post(
        MARK_READ_URL,
        {"notification_ids": [str(second.id), str(first.id)]},
        format="json",
    )
    assert remaining.json()["updated"] == 1
    assert remaining.json()["unread_count"] == 1

    all_read = owner_client.post(MARK_READ_URL, {"mark_all": True}, format="json")
    assert all_read.status_code == 200
    assert all_read.json()["updated"] == 1
    assert all_read.json()["unread_count"] == 0
    assert Notification.objects.filter(user=owner, is_read=False).count() == 0
    assert Notification.objects.get(pk=other_note.id).is_read is False
    assert Notification.objects.get(pk=third.id).is_read is True


def test_dispatch_creates_in_app_notification_and_sends_sms(monkeypatch):
    from apps.catalog.tests.helpers import make_customer as make

    user = make("09160000005")
    sent = []

    class Provider:
        def send_message(self, phone, message):
            sent.append((phone, message))

    monkeypatch.setattr("apps.accounts.sms.get_sms_provider", lambda: Provider())
    notification_services.dispatch_user_notification(
        user.id,
        title="پاسخ استعلام",
        message="قیمت اعلام شد",
        sms_text="قیمت شما اعلام شد",
        payload={"type": "quote_responded"},
    )
    notification = Notification.objects.get(user=user)
    assert notification.title == "پاسخ استعلام"
    assert notification.message == "قیمت اعلام شد"
    assert notification.payload == {"type": "quote_responded"}
    assert sent == [(user.phone_number, "قیمت شما اعلام شد")]


def test_sms_failure_still_persists_notification(monkeypatch):
    from apps.catalog.tests.helpers import make_customer as make

    user = make("09160000006")

    class FailingProvider:
        def send_message(self, phone, message):
            raise SMSDeliveryError("down")

    monkeypatch.setattr(
        "apps.accounts.sms.get_sms_provider", lambda: FailingProvider()
    )
    notification_services.dispatch_user_notification(
        user.id,
        title="اعلان",
        message="متن",
        sms_text="پیامک",
    )
    assert Notification.objects.filter(user=user, title="اعلان").count() == 1


def test_dispatch_for_missing_user_is_noop():
    import uuid

    assert (
        notification_services.send_notification_task(
            str(uuid.uuid4()), "عنوان", "متن", "sms", {}
        )
        is None
    )
