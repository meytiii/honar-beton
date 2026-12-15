import threading

import pytest
from django.db import connection, connections
from django.test.utils import CaptureQueriesContext
from django.core.files.uploadedfile import SimpleUploadedFile
import csv
import io

from apps.accounts.models import AuditLog, User
from apps.catalog import services
from apps.catalog.models import CategoryAttribute, ImportJob, ProductVariant

from .helpers import client_for, make_category, make_staff



def _make_job_via_preview():
    admin = make_staff("ContentManager", "09130000301")
    client = client_for(admin)
    category = make_category("دسته", "pg-cat")
    CategoryAttribute.objects.create(
        category=category,
        name="برند",
        code="brand",
        data_type="TEXT",
        is_required=True,
    )
    headers = list(services.FIXED_COLUMNS) + ["attr:brand*"]
    row = [
        "PG-SKU-1",
        "محصول",
        "پیش‌فرض",
        "",
        "FIXED",
        "100000",
        "عدد",
        "FALSE",
        "1",
        "",
        "",
        "ABC",
    ]
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(headers)
    writer.writerow(row)
    content = buffer.getvalue().encode("utf-8")
    response = client.post(
        f"/api/v1/admin/catalog/categories/{category.id}/import-preview/",
        {"file": SimpleUploadedFile("products.csv", content)},
        format="multipart",
    )
    assert response.status_code == 200
    return admin, client, response.json()["id"], category


@pytest.mark.django_db
@pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="PostgreSQL-specific JSONB index and row locks",
)
def test_postgres_gin_index_exists_and_jsonb_filter_query_runs():
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT indexdef FROM pg_indexes "
            "WHERE tablename = 'catalog_product' "
            "AND indexname = 'catalog_product_specs_gin'"
        )
        row = cursor.fetchone()
    assert row is not None
    assert "using gin" in row[0].lower()


@pytest.mark.django_db
@pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="select_for_update is a no-op on SQLite",
)
def test_import_commit_issues_select_for_update_on_postgres():
    admin, client, job_id, _ = _make_job_via_preview()
    with CaptureQueriesContext(connection) as context:
        response = client.post(
            f"/api/v1/admin/catalog/import-jobs/{job_id}/commit/",
            format="json",
        )
    assert response.status_code == 200
    sql = "\n".join(query["sql"].lower() for query in context.captured_queries)
    assert "for update" in sql
    assert "catalog_importjob" in sql
    assert ProductVariant.objects.get(sku="PG-SKU-1").fixed_price == 100000


@pytest.mark.skipif(
    connection.vendor != "postgresql",
    reason="Real row locking requires PostgreSQL",
)
@pytest.mark.django_db(transaction=True)
def test_concurrent_double_commit_is_idempotent_under_row_locking():
    admin, client, job_id, _ = _make_job_via_preview()
    barrier = threading.Barrier(2)
    results = []
    errors = []
    guarded = threading.Lock()

    def worker():
        connections.close_all()
        try:
            barrier.wait(timeout=10)
            job = ImportJob.objects.select_related("category").get(pk=job_id)
            actor = User.objects.get(pk=admin.id)
            committed = services.commit_import_job(job=job, actor=actor)
            with guarded:
                results.append((committed.status, committed.summary.get("committed")))
        except Exception as exc:  # pragma: no cover - failure path
            with guarded:
                errors.append(exc)
        finally:
            connections.close_all()

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)

    assert errors == []
    assert len(results) == 2
    assert [status for status, _ in results] == ["COMPLETED", "COMPLETED"]
    assert ProductVariant.objects.filter(sku="PG-SKU-1").count() == 1
    assert AuditLog.objects.filter(action="catalog.import.commit").count() == 1
