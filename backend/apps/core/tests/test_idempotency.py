import pytest
from django.urls import path
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from apps.accounts.models import AdminRole, User
from apps.accounts.serializers import AdminRoleSerializer
from apps.core.idempotency import IdempotentCreateMixin

pytestmark = [pytest.mark.django_db, pytest.mark.urls(__name__)]

URL = "/idempotent-roles/"


class IdempotentRoleCreateView(IdempotentCreateMixin, generics.CreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = AdminRoleSerializer


urlpatterns = [
    path("idempotent-roles/", IdempotentRoleCreateView.as_view(), name="idempotent-roles"),
]


def _client_for(user):
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {AccessToken.for_user(user)}")
    return client


def _user(phone="09121234567"):
    return User.objects.create_user(phone_number=phone)


def test_missing_idempotency_key_is_rejected():
    client = _client_for(_user())
    response = client.post(
        URL,
        {"name": "IdemRole", "permissions": ["quotes.respond"]},
        format="json",
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "IDEMPOTENCY_KEY_REQUIRED"
    assert not AdminRole.objects.filter(name="IdemRole").exists()


def test_replays_success_response_without_duplicate_side_effect():
    client = _client_for(_user())
    payload = {"name": "IdemRole", "permissions": ["quotes.respond"]}

    first = client.post(URL, payload, format="json", HTTP_IDEMPOTENCY_KEY="key-1")
    assert first.status_code == 201
    assert "Idempotent-Replayed" not in first

    second = client.post(URL, payload, format="json", HTTP_IDEMPOTENCY_KEY="key-1")
    assert second.status_code == 201
    assert second.json() == first.json()
    assert second["Idempotent-Replayed"] == "true"
    assert AdminRole.objects.filter(name="IdemRole").count() == 1

    conflict = client.post(
        URL,
        {"name": "DifferentRole", "permissions": []},
        format="json",
        HTTP_IDEMPOTENCY_KEY="key-1",
    )
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"
    assert not AdminRole.objects.filter(name="DifferentRole").exists()


def test_idempotency_keys_are_scoped_per_user():
    client_one = _client_for(_user("09121234567"))
    client_two = _client_for(_user("09351234567"))

    first = client_one.post(
        URL,
        {"name": "UserOneRole", "permissions": []},
        format="json",
        HTTP_IDEMPOTENCY_KEY="shared-key",
    )
    second = client_two.post(
        URL,
        {"name": "UserTwoRole", "permissions": []},
        format="json",
        HTTP_IDEMPOTENCY_KEY="shared-key",
    )
    assert first.status_code == 201
    assert second.status_code == 201
    assert not second.json()["id"] == first.json()["id"]
    assert AdminRole.objects.filter(name__in=["UserOneRole", "UserTwoRole"]).count() == 2


def test_failed_validation_does_not_cache_response_or_keep_lock():
    client = _client_for(_user())

    invalid = client.post(
        URL,
        {"name": "", "permissions": []},
        format="json",
        HTTP_IDEMPOTENCY_KEY="retry-key",
    )
    assert invalid.status_code == 400
    assert invalid.json()["error"]["code"] == "VALIDATION_ERROR"

    valid = client.post(
        URL,
        {"name": "RetryRole", "permissions": []},
        format="json",
        HTTP_IDEMPOTENCY_KEY="retry-key",
    )
    assert valid.status_code == 201
    assert AdminRole.objects.filter(name="RetryRole").count() == 1
