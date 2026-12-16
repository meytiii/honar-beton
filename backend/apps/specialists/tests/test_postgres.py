import threading

import pytest
from django.db import connection, connections
from django.test.utils import CaptureQueriesContext

from apps.accounts.models import User
from apps.core.exceptions import ConflictError
from apps.specialists import services as specialist_services
from apps.specialists.models import ProjectRequest, Specialist

from .helpers import make_specialist, project_payload

from apps.specialists.tests.conftest import (  # noqa: F401 - fixture re-exports
    admin_client,
    content_manager,
    customer,
    customer_client,
    manager_client,
    operator_client,
    order_operator,
    other_client,
    other_customer,
    sales_manager,
    sms_provider,
    super_admin,
)

pytestmark = pytest.mark.django_db


@pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="PostgreSQL-specific GIN index",
)
def test_specialist_operating_cities_gin_index_exists():
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT indexdef FROM pg_indexes "
            "WHERE tablename = 'specialists_specialist' "
            "AND indexname = 'specialist_operating_cities_gin'"
        )
        row = cursor.fetchone()
    assert row is not None
    assert "using gin" in row[0].lower()


@pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="select_for_update is a no-op on SQLite",
)
def test_project_request_submission_locks_employer_row(customer, customer_client):
    specialist = make_specialist("مهندس قفل", "lock-specialist")
    with CaptureQueriesContext(connection) as context:
        response = customer_client.post(
            "/api/v1/specialists/requests/",
            project_payload(specialist),
            format="json",
        )
    assert response.status_code == 201
    sql = "\n".join(query["sql"].lower() for query in context.captured_queries)
    assert "for update" in sql
    assert "accounts_user" in sql


@pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="Real row locking requires PostgreSQL",
)
@pytest.mark.django_db(transaction=True)
def test_concurrent_duplicate_request_to_same_specialist_only_one_succeeds(customer):
    specialist = make_specialist("مهندس همزمان", "concurrent-specialist")
    barrier = threading.Barrier(2)
    created = []
    failures = []
    guarded = threading.Lock()

    def worker():
        connections.close_all()
        try:
            barrier.wait(timeout=10)
            user = User.objects.get(pk=customer.id)
            target = Specialist.objects.get(pk=specialist.id)
            result = specialist_services.submit_project_requests(
                user=user,
                specialists=[target],
                project_city="تهران",
                property_type="ساختمان مسکونی",
                area_sqm="100",
                operation_type="اجرای نما",
                description="تست همزمانی",
            )
            with guarded:
                created.append(result[0].tracking_code)
        except Exception as exc:  # pragma: no cover - failure path
            with guarded:
                failures.append(exc)
        finally:
            connections.close_all()

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)

    assert len(created) == 1, failures
    assert len(failures) == 1
    assert isinstance(failures[0], ConflictError)
    assert ProjectRequest.objects.filter(employer=customer).count() == 1
