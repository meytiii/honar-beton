from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import AuditLog
from apps.catalog.models import ProductVariant
from apps.orders.models import CartItem
from apps.quotes.models import QuoteRequest, QuoteRequestItem
from apps.orders.tests.helpers import make_variant

pytestmark = pytest.mark.django_db

QUOTES_URL = "/api/v1/quotes/"


def submit_quote(client, key, items, customer_note=None):
    body = {
        "items": [
            {"variant_id": str(variant.id), "quantity": str(quantity)}
            for variant, quantity in items
        ]
    }
    if customer_note is not None:
        body["customer_note"] = customer_note
    return client.post(
        QUOTES_URL,
        body,
        format="json",
        HTTP_IDEMPOTENCY_KEY=key,
    )


def test_quote_submission_requires_auth_and_idempotency_key(customer_client, category):
    variant = make_variant(category, pricing_type="QUOTE", sku="Q-SUBMIT")
    anonymous = APIClient().post(
        QUOTES_URL,
        {"items": [{"variant_id": str(variant.id), "quantity": "2"}]},
        format="json",
        HTTP_IDEMPOTENCY_KEY="anon",
    )
    assert anonymous.status_code == 401

    missing_key = customer_client.post(
        QUOTES_URL,
        {"items": [{"variant_id": str(variant.id), "quantity": "2"}]},
        format="json",
    )
    assert missing_key.status_code == 400
    assert missing_key.json()["error"]["code"] == "IDEMPOTENCY_KEY_REQUIRED"
    assert QuoteRequest.objects.count() == 0

    first = submit_quote(customer_client, "quote-key-1", [(variant, 2)], "نیاز پروژه")
    assert first.status_code == 201
    body = first.json()
    assert body["status"] == "PENDING"
    assert body["tracking_code"].startswith("QR-")
    assert body["customer_note"] == "نیاز پروژه"
    assert len(body["items"]) == 1
    item = body["items"][0]
    assert item["status"] == "PENDING"
    assert item["sku"] == "Q-SUBMIT"
    assert item["product_name"]
    assert item["quote_request_status"] == "PENDING"
    quote_id = body["id"]

    replayed = submit_quote(customer_client, "quote-key-1", [(variant, 2)], "نیاز پروژه")
    assert replayed.status_code == 201
    assert replayed.headers.get("Idempotent-Replayed") == "true"
    assert replayed.json()["id"] == quote_id
    assert QuoteRequest.objects.count() == 1
    assert QuoteRequestItem.objects.count() == 1
    assert CartItem.objects.filter(cart__user=first.wsgi_request.user).count() == 1

    conflict = submit_quote(customer_client, "quote-key-1", [(variant, 3)], "نیاز پروژه")
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"


def test_quote_submission_creates_pending_cart_items_and_defaults(customer_client, category):
    variant = make_variant(category, pricing_type="QUOTE", sku="Q-PENDING")
    response = submit_quote(customer_client, "quote-pending", [(variant, 5)])
    assert response.status_code == 201
    item = QuoteRequestItem.objects.get(pk=response.json()["items"][0]["id"])
    assert item.status == "PENDING"
    assert item.expires_at is None
    cart_item = CartItem.objects.get(quote_item=item)
    assert cart_item.variant_id == variant.id
    assert cart_item.requested_quantity == item.quantity
    assert cart_item.effective_quantity == item.quantity
    assert cart_item.unit_price_snapshot is None


def test_quote_quantity_uses_moq_and_package_rounding(customer_client, category):
    variant = make_variant(
        category,
        pricing_type="QUOTE",
        sku="Q-ROUND",
        allow_decimal=True,
        package_step="1.200",
        moq="10.000",
    )
    response = submit_quote(customer_client, "quote-round", [(variant, "14.300")])
    assert response.status_code == 201
    item = QuoteRequestItem.objects.get(pk=response.json()["items"][0]["id"])
    assert str(item.quantity) == "14.400"
    cart_item = CartItem.objects.get(quote_item=item)
    assert str(cart_item.effective_quantity) == "14.400"

    too_precise = submit_quote(customer_client, "quote-bad-qty", [(variant, "1.2345")])
    assert too_precise.status_code == 400
    assert too_precise.json()["error"]["code"] == "VALIDATION_ERROR"


def test_quote_submission_validates_variant_type_activity_and_duplicates(customer_client, category):
    fixed = make_variant(category, pricing_type="FIXED", sku="Q-FIXED", fixed_price=1000)
    inactive = make_variant(
        category, pricing_type="QUOTE", sku="Q-INACTIVE", is_active=False
    )
    quote_variant = make_variant(category, pricing_type="QUOTE", sku="Q-ACTIVE")

    fixed_response = submit_quote(customer_client, "q-fixed", [(fixed, 1)])
    assert fixed_response.status_code == 400
    assert fixed_response.json()["error"]["code"] == "VALIDATION_ERROR"

    inactive_response = submit_quote(customer_client, "q-inactive", [(inactive, 1)])
    assert inactive_response.status_code == 400

    duplicate_response = customer_client.post(
        QUOTES_URL,
        {
            "items": [
                {"variant_id": str(quote_variant.id), "quantity": "1"},
                {"variant_id": str(quote_variant.id), "quantity": "2"},
            ]
        },
        format="json",
        HTTP_IDEMPOTENCY_KEY="q-dup",
    )
    assert duplicate_response.status_code == 400
    assert "items" in duplicate_response.json()["error"]["details"]
    assert QuoteRequest.objects.count() == 0


def test_admin_respond_sets_price_expiry_audit_and_sends_notification(
    customer_client, admin_client, sales_manager, category, sms_provider
):
    variant = make_variant(
        category,
        pricing_type="QUOTE",
        sku="Q-RESPOND",
        variant_name="کروم",
        product_name="نمای کروم",
    )
    submitted = submit_quote(customer_client, "q-respond", [(variant, 2)])
    assert submitted.status_code == 201
    quote_id = submitted.json()["id"]
    item_id = submitted.json()["items"][0]["id"]
    respond_url = f"/api/v1/admin/quotes/{quote_id}/items/{item_id}/"

    before = timezone.now()
    response = admin_client.patch(
        respond_url,
        {
            "quoted_unit_price": 450000,
            "validity_hours": 24,
            "admin_note": "قیمت با ارسال تا درب کارگاه",
        },
        format="json",
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "QUOTED"
    assert body["quoted_unit_price"] == 450000
    assert body["admin_note"] == "قیمت با ارسال تا درب کارگاه"
    assert body["quoted_by"] == str(sales_manager.id)
    assert body["quoted_at"] is not None
    assert body["quote_request_status"] == "ANSWERED"
    expires_at = QuoteRequestItem.objects.get(pk=item_id).expires_at
    assert expires_at is not None
    assert expires_at >= before + timedelta(hours=23, minutes=59)

    log = AuditLog.objects.get(action="quote_item.respond")
    assert log.actor == sales_manager
    assert log.entity_type == "QuoteRequestItem"
    assert str(log.entity_id) == item_id
    assert log.ip_address == "127.0.0.1"
    assert log.changes["before"]["status"] == "PENDING"
    assert log.changes["after"]["status"] == "QUOTED"
    assert log.changes["after"]["quoted_unit_price"] == 450000
    assert log.changes["after"]["quote_request_status"] == "ANSWERED"

    from apps.notifications.models import Notification

    notification = Notification.objects.get(user__phone_number="+989140000001")
    assert notification.title == "پاسخ استعلام قیمت"
    assert "QR-" in notification.message
    assert notification.payload["quote_request_id"] == quote_id
    assert notification.payload["quote_item_id"] == item_id
    assert notification.is_read is False
    assert len(sms_provider.messages) == 1
    phone, message = sms_provider.messages[0]
    assert phone == "+989140000001"
    assert "قیمت" in message

    notifications = customer_client.get("/api/v1/me/notifications/")
    assert notifications.status_code == 200
    assert notifications.json()["unread_count"] == 1
    assert notifications.json()["results"][0]["payload"]["quote_item_id"] == item_id

    reprice = admin_client.patch(respond_url, {"quoted_unit_price": 500000}, format="json")
    assert reprice.status_code == 200
    assert reprice.json()["quoted_unit_price"] == 500000
    assert AuditLog.objects.filter(action="quote_item.respond").count() == 2
    reprice_log = (
        AuditLog.objects.filter(action="quote_item.respond")
        .order_by("-created_at")
        .first()
    )
    assert reprice_log.changes["before"]["quoted_unit_price"] == 450000
    assert reprice_log.changes["after"]["quoted_unit_price"] == 500000


def test_admin_respond_validation_and_rbac(
    customer_client, admin_client, order_operator, content_manager, category
):
    variant = make_variant(category, pricing_type="QUOTE", sku="Q-ADMIN")
    quote = submit_quote(customer_client, "q-admin", [(variant, 1)]).json()
    url = f"/api/v1/admin/quotes/{quote['id']}/items/{quote['items'][0]['id']}/"

    assert APIClient().patch(url, {"quoted_unit_price": 1000}, format="json").status_code == 401

    from apps.catalog.tests.helpers import client_for

    for user in (order_operator, content_manager):
        resp = client_for(user).patch(url, {"quoted_unit_price": 1000}, format="json")
        assert resp.status_code == 403
        assert resp.json()["error"]["code"] == "PERMISSION_DENIED"

    admin_list = admin_client.get("/api/v1/admin/quotes/")
    assert admin_list.status_code == 200
    assert admin_list.json()[0]["user"]["phone_number"] == "+989140000001"
    assert client_for(order_operator).get("/api/v1/admin/quotes/").status_code == 403
    assert client_for(content_manager).get("/api/v1/admin/quotes/").status_code == 403

    for bad_price in (0, -100):
        resp = admin_client.patch(
            url, {"quoted_unit_price": bad_price}, format="json"
        )
        assert resp.status_code == 400
        assert resp.json()["error"]["code"] == "VALIDATION_ERROR"

    bad_hours = admin_client.patch(
        url, {"quoted_unit_price": 1000, "validity_hours": 0}, format="json"
    )
    assert bad_hours.status_code == 400

    missing_item = admin_client.patch(
        f"/api/v1/admin/quotes/{quote['id']}/items/00000000-0000-0000-0000-000000000000/",
        {"quoted_unit_price": 1000},
        format="json",
    )
    assert missing_item.status_code == 404

    default_hours = admin_client.patch(url, {"quoted_unit_price": 1000}, format="json")
    assert default_hours.status_code == 200
    from django.conf import settings

    item = QuoteRequestItem.objects.get(pk=quote["items"][0]["id"])
    delta = item.expires_at - item.quoted_at
    assert abs(delta.total_seconds() - settings.DEFAULT_QUOTE_VALIDITY_HOURS * 3600) < 5


def test_customer_accept_and_reject_workflows_and_ownership(
    customer_client,
    other_client,
    admin_client,
    category,
    sms_provider,
):
    variant_a = make_variant(category, pricing_type="QUOTE", sku="Q-A")
    variant_b = make_variant(category, pricing_type="QUOTE", sku="Q-B")
    variant_c = make_variant(category, pricing_type="QUOTE", sku="Q-C")
    submitted = customer_client.post(
        QUOTES_URL,
        {
            "items": [
                {"variant_id": str(variant_a.id), "quantity": "2"},
                {"variant_id": str(variant_b.id), "quantity": "3"},
                {"variant_id": str(variant_c.id), "quantity": "4"},
            ]
        },
        format="json",
        HTTP_IDEMPOTENCY_KEY="q-multi",
    )
    assert submitted.status_code == 201
    quote = submitted.json()
    quote_id = quote["id"]
    items = {item["sku"]: item for item in quote["items"]}

    first_respond = admin_client.patch(
        f"/api/v1/admin/quotes/{quote_id}/items/{items['Q-A']['id']}/",
        {"quoted_unit_price": 100000, "validity_hours": 48},
        format="json",
    )
    assert first_respond.status_code == 200
    assert first_respond.json()["quote_request_status"] == "PARTIALLY_ANSWERED"

    anonymous = APIClient().post(
        f"/api/v1/quotes/{quote_id}/items/{items['Q-A']['id']}/decide/",
        {"decision": "ACCEPT"},
        format="json",
    )
    assert anonymous.status_code == 401
    wrong_owner = other_client.post(
        f"/api/v1/quotes/{quote_id}/items/{items['Q-A']['id']}/decide/",
        {"decision": "ACCEPT"},
        format="json",
    )
    assert wrong_owner.status_code == 404
    assert other_client.get(f"/api/v1/quotes/{quote_id}/").status_code == 404
    assert other_client.get(QUOTES_URL).json() == []

    accept = customer_client.post(
        f"/api/v1/quotes/{quote_id}/items/{items['Q-A']['id']}/decide/",
        {"decision": "ACCEPT"},
        format="json",
    )
    assert accept.status_code == 200
    assert accept.json()["status"] == "ACCEPTED"
    assert accept.json()["quote_request_status"] == "PARTIALLY_ANSWERED"
    cart_item = CartItem.objects.get(quote_item_id=items["Q-A"]["id"])
    assert str(cart_item.effective_quantity) == "2.000"
    assert cart_item.unit_price_snapshot == 100000

    repeat_accept = customer_client.post(
        f"/api/v1/quotes/{quote_id}/items/{items['Q-A']['id']}/decide/",
        {"decision": "ACCEPT"},
        format="json",
    )
    assert repeat_accept.status_code == 409

    pending_decision = customer_client.post(
        f"/api/v1/quotes/{quote_id}/items/{items['Q-B']['id']}/decide/",
        {"decision": "ACCEPT"},
        format="json",
    )
    assert pending_decision.status_code == 400

    admin_client.patch(
        f"/api/v1/admin/quotes/{quote_id}/items/{items['Q-B']['id']}/",
        {"quoted_unit_price": 200000},
        format="json",
    )
    reject = customer_client.post(
        f"/api/v1/quotes/{quote_id}/items/{items['Q-B']['id']}/decide/",
        {"decision": "REJECT"},
        format="json",
    )
    assert reject.status_code == 200
    assert reject.json()["status"] == "REJECTED"
    assert not CartItem.objects.filter(quote_item_id=items["Q-B"]["id"]).exists()

    admin_client.patch(
        f"/api/v1/admin/quotes/{quote_id}/items/{items['Q-C']['id']}/",
        {"quoted_unit_price": 300000},
        format="json",
    )
    last_accept = customer_client.post(
        f"/api/v1/quotes/{quote_id}/items/{items['Q-C']['id']}/decide/",
        {"decision": "ACCEPT"},
        format="json",
    )
    assert last_accept.status_code == 200
    assert last_accept.json()["quote_request_status"] == "CLOSED"

    detail = customer_client.get(f"/api/v1/quotes/{quote_id}/")
    assert detail.status_code == 200
    statuses = {item["sku"]: item["status"] for item in detail.json()["items"]}
    assert statuses == {"Q-A": "ACCEPTED", "Q-B": "REJECTED", "Q-C": "ACCEPTED"}

    reject_price_change = admin_client.patch(
        f"/api/v1/admin/quotes/{quote_id}/items/{items['Q-A']['id']}/",
        {"quoted_unit_price": 999999},
        format="json",
    )
    assert reject_price_change.status_code == 409


def test_quote_expiration_lazy_checks_and_prevent_acceptance(
    customer_client, admin_client, category, sms_provider
):
    variant = make_variant(category, pricing_type="QUOTE", sku="Q-EXPIRE")
    quote = submit_quote(customer_client, "q-expire", [(variant, 1)]).json()
    quote_id = quote["id"]
    item_id = quote["items"][0]["id"]
    respond = admin_client.patch(
        f"/api/v1/admin/quotes/{quote_id}/items/{item_id}/",
        {"quoted_unit_price": 150000, "validity_hours": 1},
        format="json",
    )
    assert respond.status_code == 200
    QuoteRequestItem.objects.filter(pk=item_id).update(
        expires_at=timezone.now() - timedelta(minutes=1)
    )

    list_response = customer_client.get(QUOTES_URL)
    assert list_response.status_code == 200
    listed = list_response.json()[0]
    assert listed["items"][0]["status"] == "EXPIRED"
    assert listed["status"] == "EXPIRED"

    decide = customer_client.post(
        f"/api/v1/quotes/{quote_id}/items/{item_id}/decide/",
        {"decision": "ACCEPT"},
        format="json",
    )
    assert decide.status_code == 409
    assert decide.json()["error"]["code"] == "CONFLICT"

    reprice_expired = admin_client.patch(
        f"/api/v1/admin/quotes/{quote_id}/items/{item_id}/",
        {"quoted_unit_price": 160000},
        format="json",
    )
    assert reprice_expired.status_code == 409

    assert QuoteRequestItem.objects.get(pk=item_id).status == "EXPIRED"


def test_accept_after_pending_cart_item_removed_recreates_cart_item(
    customer_client, admin_client, category, sms_provider
):
    variant = make_variant(category, pricing_type="QUOTE", sku="Q-READD")
    quote = submit_quote(customer_client, "q-readd", [(variant, 2)]).json()
    quote_id = quote["id"]
    item_id = quote["items"][0]["id"]
    cart_item = CartItem.objects.get(quote_item_id=item_id)
    deleted = customer_client.delete(f"/api/v1/cart/items/{cart_item.id}/")
    assert deleted.status_code == 204
    assert not CartItem.objects.filter(quote_item_id=item_id).exists()

    admin_client.patch(
        f"/api/v1/admin/quotes/{quote_id}/items/{item_id}/",
        {"quoted_unit_price": 120000},
        format="json",
    )
    accepted = customer_client.post(
        f"/api/v1/quotes/{quote_id}/items/{item_id}/decide/",
        {"decision": "ACCEPT"},
        format="json",
    )
    assert accepted.status_code == 200
    recreated = CartItem.objects.get(quote_item_id=item_id)
    assert recreated.unit_price_snapshot == 120000


def test_expire_overdue_quote_items_celery_task(customer_client, admin_client, category, sms_provider):
    from apps.quotes import tasks

    variant = make_variant(category, pricing_type="QUOTE", sku="Q-TASK")
    quote = submit_quote(customer_client, "q-task", [(variant, 1)]).json()
    admin_client.patch(
        f"/api/v1/admin/quotes/{quote['id']}/items/{quote['items'][0]['id']}/",
        {"quoted_unit_price": 100000},
        format="json",
    )
    QuoteRequestItem.objects.filter(
        quote_request_id=quote["id"]
    ).update(expires_at=timezone.now() - timedelta(seconds=1))
    result = tasks.expire_overdue_quotes_task()
    assert result == 1
    item = QuoteRequestItem.objects.get(quote_request_id=quote["id"])
    assert item.status == "EXPIRED"
