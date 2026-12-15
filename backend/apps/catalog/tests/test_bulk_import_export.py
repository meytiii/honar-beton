import csv
import io
from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from openpyxl import Workbook, load_workbook

from apps.accounts.models import AuditLog, User
from apps.catalog import services, tasks
from apps.catalog.models import CategoryAttribute, ImportJob, Product, ProductVariant

from .helpers import client_for, make_category, make_customer, make_product, make_staff

pytestmark = pytest.mark.django_db

BASE = "/api/v1/admin/catalog"
FIXED = list(services.FIXED_COLUMNS)
ATTR_HEADERS = ["attr:brand*", "attr:strength", "attr:finish*", "attr:waterproof"]
HEADERS = FIXED + ATTR_HEADERS


def _preview_url(category):
    return f"{BASE}/categories/{category.id}/import-preview/"


def _template_url(category):
    return f"{BASE}/categories/{category.id}/import-template/"


def _export_url(category):
    return f"{BASE}/categories/{category.id}/export/"


def _commit_url(job_id):
    return f"{BASE}/import-jobs/{job_id}/commit/"


def make_csv(headers, rows):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(headers)
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8-sig")


def make_xlsx(headers, rows):
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(headers)
    for row in rows:
        sheet.append(row)
    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def read_xlsx(content):
    workbook = load_workbook(BytesIO(content), data_only=True)
    sheet = workbook.active
    return [list(row) for row in sheet.iter_rows(values_only=True)]


def upload(client, category, content, filename="products.csv"):
    upload_file = SimpleUploadedFile(filename, content)
    return client.post(
        _preview_url(category),
        {"file": upload_file},
        format="multipart",
    )


def valid_row(sku="SKU-001", **overrides):
    row = {
        "sku": sku,
        "product_name": "محصول یک",
        "variant_name": "کروم",
        "description": "توضیح محصول",
        "pricing_type": "FIXED",
        "fixed_price_toman": "250000",
        "sales_unit": "مترمربع",
        "allow_decimal": "TRUE",
        "package_step": "1.2",
        "min_order_qty": "10",
        "stock_qty": "100",
        "attr:brand*": "ABC",
        "attr:strength": "30",
        "attr:finish*": "کروم",
        "attr:waterproof": "TRUE",
    }
    row.update(overrides)
    return [row[header] for header in HEADERS]


@pytest.fixture
def admin_user():
    return make_staff("ContentManager", "09130000201")


@pytest.fixture
def admin_client(admin_user):
    return client_for(admin_user)


@pytest.fixture
def schema():
    parent = make_category("مصالح", "materials")
    child = make_category("نما", "facade", parent=parent)
    CategoryAttribute.objects.create(
        category=parent,
        name="برند",
        code="brand",
        data_type="TEXT",
        is_required=True,
    )
    CategoryAttribute.objects.create(
        category=parent,
        name="مقاومت",
        code="strength",
        data_type="INTEGER",
    )
    CategoryAttribute.objects.create(
        category=child,
        name="پرداخت سطح",
        code="finish",
        data_type="SELECT",
        options=["کروم", "طلایی"],
        is_required=True,
    )
    CategoryAttribute.objects.create(
        category=child,
        name="ضدآب",
        code="waterproof",
        data_type="BOOLEAN",
    )
    return parent, child


def test_import_template_contains_fixed_and_inherited_dynamic_columns(
    admin_client, schema
):
    _, child = schema
    response = admin_client.get(_template_url(child))
    assert response.status_code == 200
    assert (
        response["Content-Type"]
        == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    assert "attachment" in response["Content-Disposition"]
    rows = read_xlsx(response.content)
    assert rows[0] == HEADERS
    assert len(rows) == 1


def test_preview_csv_tags_create_and_update_without_writing(admin_client, schema):
    _, child = schema
    make_product(
        child,
        "محصول قبلی",
        "existing-product",
        specifications={"brand": "OLD", "finish": "طلایی"},
        variants=[
            {
                "sku": "SKU-EXIST",
                "pricing_type": "FIXED",
                "fixed_price": 100000,
                "sales_unit": "عدد",
                "is_default": True,
            }
        ],
    )
    content = make_csv(
        HEADERS,
        [
            valid_row("SKU-NEW"),
            valid_row(
                "SKU-EXIST",
                product_name="محصول به‌روزرسانی",
                attr__=None,
                **{
                    "attr:brand*": "NEW",
                    "attr:finish*": "طلایی",
                },
            ),
        ],
    )
    response = upload(admin_client, child, content)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "PREVIEW_READY"
    summary = body["summary"]
    assert summary["total_rows"] == 2
    assert summary["valid_count"] == 2
    assert summary["error_count"] == 0
    assert summary["row_errors"] == []
    assert [row["action"] for row in summary["valid_rows"]] == ["CREATE", "UPDATE"]
    first = summary["valid_rows"][0]
    assert first["row"] == 2
    assert first["sku"] == "SKU-NEW"
    assert first["fixed_price_toman"] == 250000
    assert first["allow_decimal"] is True
    assert first["package_step"] == 1.2
    assert first["min_order_qty"] == 10.0
    assert first["stock_qty"] == 100.0
    assert first["specifications"] == {
        "brand": "ABC",
        "strength": 30,
        "finish": "کروم",
        "waterproof": True,
    }
    assert Product.objects.filter(name="محصول یک").count() == 0
    assert ImportJob.objects.filter(pk=body["id"], status="PREVIEW_READY").exists()


def test_preview_xlsx_with_native_boolean_and_numeric_cells(admin_client, schema):
    _, child = schema
    row = valid_row(
        "SKU-XLSX",
        pricing_type="QUOTE",
        fixed_price_toman="",
        allow_decimal="true",
        stock_qty="",
    )
    # Replace string booleans with actual spreadsheet booleans.
    row[HEADERS.index("allow_decimal")] = True
    row[HEADERS.index("attr:waterproof")] = True
    content = make_xlsx(HEADERS, [row])
    response = upload(admin_client, child, content, filename="products.xlsx")
    assert response.status_code == 200
    summary = response.json()["summary"]
    assert summary["valid_count"] == 1
    parsed = summary["valid_rows"][0]
    assert parsed["pricing_type"] == "QUOTE"
    assert parsed["fixed_price_toman"] is None
    assert parsed["allow_decimal"] is True
    assert parsed["stock_qty"] is None
    assert parsed["specifications"]["strength"] == 30
    assert parsed["specifications"]["waterproof"] is True


def test_preview_reports_persian_row_and_column_errors(admin_client, schema):
    _, child = schema
    other_category = make_category("دیگر", "other-cat")
    make_product(
        other_category,
        "محصول دسته دیگر",
        "other-product",
        variants=[
            {
                "sku": "SKU-OTHER",
                "pricing_type": "QUOTE",
                "fixed_price": None,
                "sales_unit": "عدد",
                "is_default": True,
            }
        ],
    )
    bad_row = valid_row(
        "SKU-BAD",
        product_name="",
        pricing_type="BARTER",
        fixed_price_toman="0",
        sales_unit="",
        allow_decimal="maybe",
        package_step="0",
        min_order_qty="-1",
        stock_qty="-5",
        **{
            "attr:brand*": "",
            "attr:strength": "abc",
            "attr:finish*": "مس",
            "attr:waterproof": "maybe",
        },
    )
    content = make_csv(
        HEADERS,
        [
            valid_row("SKU-VALID-1"),
            valid_row("SKU-VALID-1"),
            bad_row,
            valid_row("SKU-OTHER"),
            valid_row("SKU-VALID-2"),
        ],
    )
    response = upload(admin_client, child, content)
    assert response.status_code == 200
    summary = response.json()["summary"]
    assert summary["total_rows"] == 5
    assert summary["valid_count"] == 2
    assert summary["error_count"] == 3
    assert summary["error_rows"] == 3

    errors_by_row = {item["row"]: item for item in summary["row_errors"]}
    duplicate = errors_by_row[3]["errors"]
    assert "تکراری" in duplicate["sku"]

    bad_errors = errors_by_row[4]["errors"]
    expected_columns = {
        "product_name",
        "pricing_type",
        "fixed_price_toman",
        "sales_unit",
        "allow_decimal",
        "package_step",
        "min_order_qty",
        "stock_qty",
        "attr:brand",
        "attr:strength",
        "attr:finish",
        "attr:waterproof",
    }
    assert expected_columns <= set(bad_errors)
    assert "الزامی" in bad_errors["product_name"]
    assert "FIXED" in bad_errors["pricing_type"] or "QUOTE" in bad_errors["pricing_type"]
    assert "صفر" in bad_errors["fixed_price_toman"]
    assert "گزینه" in bad_errors["attr:finish"]
    assert "عدد صحیح" in bad_errors["attr:strength"]

    wrong_category = errors_by_row[5]["errors"]
    assert "دسته‌بندی دیگری" in wrong_category["sku"]


def test_import_file_level_errors(admin_client, schema):
    _, child = schema

    no_sku = make_csv(
        ["product_name", "pricing_type", "sales_unit"],
        [["محصول", "QUOTE", "عدد"]],
    )
    response = upload(admin_client, child, no_sku)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "sku" in response.json()["error"]["details"]["file"][0]
    assert ImportJob.objects.filter(status="FAILED").exists()

    unknown_column = make_csv(
        HEADERS + ["attr:unknown"],
        [valid_row("SKU-UNK") + ["x"]],
    )
    response = upload(admin_client, child, unknown_column)
    assert response.status_code == 400
    assert "attr:unknown" in response.json()["error"]["details"]["file"][0]

    unsupported = upload(admin_client, child, b"data", filename="products.txt")
    assert unsupported.status_code == 400
    assert "file" in unsupported.json()["error"]["details"]

    empty = upload(admin_client, child, b"")
    assert empty.status_code == 400

    missing_category = admin_client.post(
        f"{BASE}/categories/{'00000000-0000-0000-0000-000000000000'}/import-preview/",
        {"file": SimpleUploadedFile("a.csv", make_csv(HEADERS, [valid_row()]))},
        format="multipart",
    )
    assert missing_category.status_code == 404


def test_commit_upserts_atomically_is_idempotent_and_audited(
    admin_client, admin_user, schema
):
    _, child = schema
    existing_product = make_product(
        child,
        "محصول قبلی",
        "existing-product",
        specifications={"brand": "OLD", "finish": "طلایی"},
        variants=[
            {
                "sku": "SKU-EXIST",
                "variant_name": "قدیمی",
                "pricing_type": "FIXED",
                "fixed_price": 100000,
                "sales_unit": "عدد",
                "is_default": True,
            }
        ],
    )
    content = make_csv(
        HEADERS,
        [
            valid_row("SKU-NEW"),
            valid_row(
                "SKU-EXIST",
                product_name="محصول به‌روزرسانی",
                description="توضیح تازه",
                fixed_price_toman="333000",
                **{
                    "attr:brand*": "NEW",
                    "attr:strength": "45",
                    "attr:finish*": "طلایی",
                    "attr:waterproof": "FALSE",
                },
            ),
        ],
    )
    preview = upload(admin_client, child, content)
    assert preview.status_code == 200
    job_id = preview.json()["id"]

    committed = admin_client.post(_commit_url(job_id), format="json")
    assert committed.status_code == 200
    body = committed.json()
    assert body["status"] == "COMPLETED"
    assert body["summary"]["committed"] == {"created": 1, "updated": 1, "total": 2}

    created_product = Product.objects.get(
        variants__sku="SKU-NEW", category=child
    )
    variant = created_product.variants.get(sku="SKU-NEW")
    assert variant.variant_name == "کروم"
    assert variant.pricing_type == "FIXED"
    assert variant.fixed_price == 250000
    assert variant.sales_unit == "مترمربع"
    assert variant.allow_decimal_quantity is True
    assert str(variant.package_step) == "1.200"
    assert str(variant.min_order_quantity) == "10.000"
    assert str(variant.stock_quantity) == "100.000"
    assert variant.is_default is True
    assert created_product.specifications == {
        "brand": "ABC",
        "strength": 30,
        "finish": "کروم",
        "waterproof": True,
    }

    existing_product.refresh_from_db()
    updated_variant = ProductVariant.objects.get(sku="SKU-EXIST")
    assert existing_product.name == "محصول به‌روزرسانی"
    assert existing_product.slug == "existing-product"
    assert existing_product.description == "توضیح تازه"
    assert existing_product.specifications == {
        "brand": "NEW",
        "strength": 45,
        "finish": "طلایی",
        "waterproof": False,
    }
    assert updated_variant.fixed_price == 333000

    audit = AuditLog.objects.get(action="catalog.import.commit")
    assert audit.actor == admin_user
    assert audit.entity_type == "ImportJob"
    assert str(audit.entity_id) == job_id
    assert audit.ip_address == "127.0.0.1"
    assert audit.changes["before"] == {"status": "PREVIEW_READY"}
    assert audit.changes["after"]["status"] == "COMPLETED"
    assert audit.changes["after"]["created"] == 1
    assert audit.changes["after"]["updated"] == 1

    product_count = Product.objects.count()
    variant_count = ProductVariant.objects.count()
    repeated = admin_client.post(_commit_url(job_id), format="json")
    assert repeated.status_code == 200
    assert repeated.json()["status"] == "COMPLETED"
    assert Product.objects.count() == product_count
    assert ProductVariant.objects.count() == variant_count
    assert AuditLog.objects.filter(action="catalog.import.commit").count() == 1


def test_commit_validation_and_status_conflicts(admin_client, schema):
    _, child = schema
    error_only = make_csv(
        HEADERS,
        [valid_row("SKU-ERR", product_name="")],
    )
    preview = upload(admin_client, child, error_only)
    assert preview.status_code == 200
    job_id = preview.json()["id"]
    assert preview.json()["summary"]["valid_count"] == 0
    no_valid = admin_client.post(_commit_url(job_id), format="json")
    assert no_valid.status_code == 400
    assert "valid_rows" in no_valid.json()["error"]["details"]

    pending = ImportJob.objects.create(
        uploaded_by=User.objects.get(phone_number="+989130000201"),
        category=child,
        file_key="x.csv",
        status="PENDING",
    )
    assert admin_client.post(_commit_url(pending.id), format="json").status_code == 400

    processing = ImportJob.objects.create(
        uploaded_by=pending.uploaded_by,
        category=child,
        file_key="y.csv",
        status="PROCESSING",
    )
    processing_resp = admin_client.post(_commit_url(processing.id), format="json")
    assert processing_resp.status_code == 409
    assert processing_resp.json()["error"]["code"] == "CONFLICT"


def test_large_import_validation_and_commit_use_celery_status_tracking(
    admin_client, admin_user, schema, settings, monkeypatch
):
    _, child = schema
    settings.CATALOG_IMPORT_ASYNC_THRESHOLD = 1
    validation_calls = []
    monkeypatch.setattr(
        "apps.catalog.tasks.validate_import_job_task.delay",
        lambda job_id: validation_calls.append(job_id),
    )
    content = make_csv(
        HEADERS,
        [valid_row("SKU-ASYNC-1"), valid_row("SKU-ASYNC-2")],
    )
    response = upload(admin_client, child, content)
    assert response.status_code == 202
    body = response.json()
    assert body["status"] == "VALIDATING"
    job_id = body["id"]
    assert validation_calls == [job_id]

    tasks.validate_import_job_task(job_id)
    job = ImportJob.objects.get(pk=job_id)
    assert job.status == "PREVIEW_READY"
    assert job.summary["valid_count"] == 2

    commit_calls = []
    monkeypatch.setattr(
        "apps.catalog.tasks.commit_import_job_task.delay",
        lambda job_id, actor_id, ip: commit_calls.append((job_id, actor_id, ip)),
    )
    commit_response = admin_client.post(_commit_url(job_id), format="json")
    assert commit_response.status_code == 202
    assert commit_response.json()["status"] == "PROCESSING"
    assert commit_calls[0][0] == job_id
    assert commit_calls[0][1] == str(admin_user.id)

    conflict = admin_client.post(_commit_url(job_id), format="json")
    assert conflict.status_code == 409

    tasks.commit_import_job_task(job_id, str(admin_user.id), "127.0.0.1")
    job.refresh_from_db()
    assert job.status == "COMPLETED"
    assert ProductVariant.objects.filter(
        sku__in=["SKU-ASYNC-1", "SKU-ASYNC-2"]
    ).count() == 2
    audit = AuditLog.objects.get(action="catalog.import.commit")
    assert audit.ip_address == "127.0.0.1"


def test_export_xlsx_headers_values_and_filters(admin_client, schema):
    parent, child = schema
    p1 = make_product(
        child,
        "محصول یک",
        "export-one",
        specifications={
            "brand": "ABC",
            "strength": 30,
            "finish": "کروم",
            "waterproof": True,
        },
        description="توضیح یک",
        variants=[
            {
                "sku": "EXP-1",
                "variant_name": "کروم",
                "pricing_type": "FIXED",
                "fixed_price": 120000,
                "sales_unit": "مترمربع",
                "allow_decimal_quantity": True,
                "package_step": "1.200",
                "min_order_quantity": "5.000",
                "stock_quantity": "12.500",
                "is_default": True,
            }
        ],
    )
    make_product(
        child,
        "محصول دو",
        "export-two",
        specifications={"brand": "XYZ", "finish": "طلایی"},
        variants=[
            {
                "sku": "EXP-2",
                "pricing_type": "QUOTE",
                "fixed_price": None,
                "sales_unit": "عدد",
                "is_default": True,
            }
        ],
    )
    make_product(
        child,
        "محصول غیرفعال",
        "export-inactive",
        is_active=False,
        specifications={"brand": "OFF", "finish": "کروم"},
        variants=[
            {
                "sku": "EXP-3",
                "pricing_type": "FIXED",
                "fixed_price": 99000,
                "sales_unit": "عدد",
                "is_default": True,
            }
        ],
    )
    make_product(
        parent,
        "محصول والد",
        "export-parent",
        specifications={"brand": "PARENT"},
        variants=[
            {
                "sku": "EXP-PARENT",
                "pricing_type": "QUOTE",
                "fixed_price": None,
                "sales_unit": "عدد",
                "is_default": True,
            }
        ],
    )

    response = admin_client.get(_export_url(child))
    assert response.status_code == 200
    rows = read_xlsx(response.content)
    assert rows[0] == HEADERS
    by_sku = {row[0]: dict(zip(rows[0], row)) for row in rows[1:]}
    assert set(by_sku) == {"EXP-1", "EXP-2", "EXP-3"}

    exported = by_sku["EXP-1"]
    assert exported["product_name"] == "محصول یک"
    assert exported["variant_name"] == "کروم"
    assert exported["description"] == "توضیح یک"
    assert exported["pricing_type"] == "FIXED"
    assert exported["fixed_price_toman"] == 120000
    assert exported["sales_unit"] == "مترمربع"
    assert exported["allow_decimal"] == "TRUE"
    assert exported["package_step"] == 1.2
    assert exported["min_order_qty"] == 5.0
    assert exported["stock_qty"] == 12.5
    assert exported["attr:brand*"] == "ABC"
    assert exported["attr:strength"] == 30
    assert exported["attr:finish*"] == "کروم"
    assert exported["attr:waterproof"] == "TRUE"
    assert p1.is_active is True

    fixed_only = admin_client.get(_export_url(child), {"pricing_type": "FIXED"})
    fixed_skus = {row[0] for row in read_xlsx(fixed_only.content)[1:]}
    assert fixed_skus == {"EXP-1", "EXP-3"}

    active_only = admin_client.get(_export_url(child), {"is_active": "true"})
    assert {row[0] for row in read_xlsx(active_only.content)[1:]} == {
        "EXP-1",
        "EXP-2",
    }

    searched = admin_client.get(_export_url(child), {"search": "توضیح یک"})
    assert {row[0] for row in read_xlsx(searched.content)[1:]} == {"EXP-1"}

    invalid = admin_client.get(_export_url(child), {"is_active": "maybe"})
    assert invalid.status_code == 400
    assert "is_active" in invalid.json()["error"]["details"]

    parent_export = admin_client.get(_export_url(parent))
    assert {row[0] for row in read_xlsx(parent_export.content)[1:]} == {
        "EXP-PARENT"
    }

    empty_category = make_category("خالی", "empty-cat")
    empty_export = admin_client.get(_export_url(empty_category))
    assert empty_export.status_code == 200
    assert len(read_xlsx(empty_export.content)) == 1
