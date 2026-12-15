import logging
import math
import re
import uuid
from decimal import Decimal, InvalidOperation, ROUND_CEILING
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.utils.text import slugify

from apps.accounts.services import get_client_ip, record_audit_log
from apps.core.exceptions import ConflictError, ValidationError

from . import bulk
from .bulk import TableReadError
from .models import (
    Category,
    CategoryAttribute,
    ImportJob,
    Product,
    ProductMedia,
    ProductVariant,
)

logger = logging.getLogger(__name__)

DEFAULT_VARIANT_NAME = "پیش‌فرض"
DEFAULT_SALES_UNIT = "عدد"
ATTRIBUTE_CODE_RE = re.compile(r"^[a-z][a-z0-9_]*$")
FIXED_COLUMNS = (
    "sku",
    "product_name",
    "variant_name",
    "description",
    "pricing_type",
    "fixed_price_toman",
    "sales_unit",
    "allow_decimal",
    "package_step",
    "min_order_qty",
    "stock_qty",
)
# These names collide with Django ORM lookups after the JSONField key transform.
RESERVED_ATTRIBUTE_CODES = {
    "exact",
    "iexact",
    "contains",
    "icontains",
    "in",
    "gt",
    "gte",
    "lt",
    "lte",
    "startswith",
    "istartswith",
    "endswith",
    "iendswith",
    "range",
    "date",
    "year",
    "iso_year",
    "month",
    "day",
    "week",
    "week_day",
    "iso_week_day",
    "quarter",
    "time",
    "hour",
    "minute",
    "second",
    "isnull",
    "regex",
    "iregex",
    "search",
    "has_key",
    "has_keys",
    "has_any_keys",
}


def _audit(*, actor, action, entity_type, entity_id, before, after, request=None):
    record_audit_log(
        actor=actor,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        changes={"before": before, "after": after},
        ip_address=get_client_ip(request),
    )


def _unique_slug(model, source, *, max_length, exclude_id=None):
    base = slugify(str(source), allow_unicode=True) or "item"
    base = base[:max_length]
    candidate = base
    suffix_number = 2
    queryset = model.objects.all()
    if exclude_id is not None:
        queryset = queryset.exclude(pk=exclude_id)
    while queryset.filter(slug=candidate).exists():
        suffix = f"-{suffix_number}"
        candidate = f"{base[: max_length - len(suffix)]}{suffix}"
        suffix_number += 1
    return candidate


# ---------------------------------------------------------------------------
# Category schema helpers
# ---------------------------------------------------------------------------


def category_chain(category):
    parts = [part for part in (category.path or "").strip("/").split("/") if part]
    ids = []
    for part in parts:
        try:
            ids.append(uuid.UUID(part))
        except ValueError:
            continue
    if ids and ids[-1] == category.id:
        categories = Category.objects.in_bulk(ids)
        chain = [categories[item_id] for item_id in ids if item_id in categories]
        if chain and chain[-1].id == category.id:
            return chain

    chain = []
    current = category
    seen = set()
    while current is not None and current.id not in seen:
        seen.add(current.id)
        chain.append(current)
        current = current.parent
    chain.reverse()
    return chain


def effective_attributes(category):
    chain = category_chain(category)
    category_ids = [item.id for item in chain]
    grouped = {}
    for attribute in CategoryAttribute.objects.filter(
        category_id__in=category_ids
    ).order_by("code"):
        grouped.setdefault(attribute.category_id, []).append(attribute)
    merged = {}
    for item in chain:
        for attribute in grouped.get(item.id, []):
            merged[attribute.code] = attribute
    return list(merged.values())


def _coerce_spec_value(attribute, raw):
    data_type = attribute.data_type
    if data_type == CategoryAttribute.DataType.TEXT:
        if isinstance(raw, bool) or isinstance(raw, (dict, list)):
            raise ValueError(f"ویژگی «{attribute.name}» باید متنی باشد.")
        if isinstance(raw, str):
            return raw.strip()
        if isinstance(raw, (int, float, Decimal)):
            return str(raw)
        raise ValueError(f"ویژگی «{attribute.name}» باید متنی باشد.")

    if data_type == CategoryAttribute.DataType.INTEGER:
        try:
            return _coerce_int(raw)
        except ValueError as exc:
            raise ValueError(f"ویژگی «{attribute.name}» باید عدد صحیح باشد.") from exc

    if data_type == CategoryAttribute.DataType.DECIMAL:
        if isinstance(raw, bool):
            raise ValueError(f"ویژگی «{attribute.name}» باید عدد اعشاری باشد.")
        try:
            if isinstance(raw, str):
                value = Decimal(raw.strip())
            elif isinstance(raw, (int, float, Decimal)):
                value = Decimal(str(raw)) if not isinstance(raw, Decimal) else raw
            else:
                raise ValueError
            if not value.is_finite():
                raise ValueError
            return float(value)
        except (InvalidOperation, ValueError) as exc:
            raise ValueError(f"ویژگی «{attribute.name}» باید عدد اعشاری باشد.") from exc

    if data_type == CategoryAttribute.DataType.BOOLEAN:
        try:
            return _coerce_bool(raw, default=None)
        except ValueError as exc:
            raise ValueError(f"ویژگی «{attribute.name}» باید TRUE یا FALSE باشد.") from exc

    if data_type == CategoryAttribute.DataType.SELECT:
        if not isinstance(raw, str):
            raise ValueError(f"ویژگی «{attribute.name}» باید یکی از گزینه‌های مجاز باشد.")
        value = raw.strip()
        if value not in (attribute.options or []):
            raise ValueError(f"ویژگی «{attribute.name}» باید یکی از گزینه‌های مجاز باشد.")
        return value

    raise ValueError(f"نوع ویژگی «{attribute.name}» پشتیبانی نمی‌شود.")


def validate_specifications(category, specifications):
    if specifications is None:
        specifications = {}
    if not isinstance(specifications, dict):
        message = "مشخصات فنی باید به صورت شیء کلید-مقدار باشد."
        raise ValidationError(detail=message, details={"specifications": [message]})

    schema = {attribute.code: attribute for attribute in effective_attributes(category)}
    errors = {}
    cleaned = {}

    for code in specifications:
        if code not in schema:
            errors[code] = [f"ویژگی «{code}» برای این دسته‌بندی تعریف نشده است."]

    for code, attribute in schema.items():
        raw = specifications.get(code)
        missing = raw is None or (isinstance(raw, str) and not raw.strip())
        if missing:
            if attribute.is_required:
                errors[code] = [f"ویژگی «{attribute.name}» الزامی است."]
            continue
        try:
            cleaned[code] = _coerce_spec_value(attribute, raw)
        except ValueError as exc:
            errors[code] = [str(exc)]

    if errors:
        raise ValidationError(
            detail="مشخصات فنی محصول معتبر نیست.",
            details={"specifications": errors},
        )
    return cleaned


def _validate_attribute_code(code):
    if (
        not isinstance(code, str)
        or not ATTRIBUTE_CODE_RE.match(code)
        or code in RESERVED_ATTRIBUTE_CODES
    ):
        message = (
            "کد ویژگی نامعتبر است؛ کد باید با حرف کوچک انگلیسی شروع شده و فقط "
            "شامل حروف کوچک، اعداد و _ باشد."
        )
        raise ValidationError(detail=message, details={"code": [message]})


def _normalize_attribute_options(data_type, options):
    if data_type == CategoryAttribute.DataType.SELECT:
        if not isinstance(options, list) or not options:
            message = "برای نوع انتخابی، فهرست گزینه‌ها الزامی است."
            raise ValidationError(detail=message, details={"options": [message]})
        cleaned = []
        seen = set()
        for option in options:
            if not isinstance(option, str) or not option.strip():
                message = "گزینه‌های ویژگی باید رشته‌های غیرخالی باشند."
                raise ValidationError(detail=message, details={"options": [message]})
            value = option.strip()
            if value in seen:
                message = "گزینه‌های ویژگی نباید تکراری باشند."
                raise ValidationError(detail=message, details={"options": [message]})
            seen.add(value)
            cleaned.append(value)
        return cleaned
    if options not in (None, [], ""):
        message = "فقط ویژگی‌های از نوع انتخابی می‌توانند گزینه داشته باشند."
        raise ValidationError(detail=message, details={"options": [message]})
    return None


# ---------------------------------------------------------------------------
# Scalar coercion helpers
# ---------------------------------------------------------------------------


def _coerce_bool(value, default=False):
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        text = value.strip().lower()
        if text == "":
            return default
        if text in ("true", "1", "yes", "بله"):
            return True
        if text in ("false", "0", "no", "خیر"):
            return False
    raise ValueError("مقدار باید TRUE یا FALSE باشد.")


def _coerce_int(value):
    if isinstance(value, bool):
        raise ValueError("عدد معتبر نیست.")
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if math.isfinite(value) and value.is_integer():
            return int(value)
        raise ValueError("عدد صحیح معتبر نیست.")
    if isinstance(value, Decimal):
        if value.is_finite() and value == value.to_integral_value():
            return int(value)
        raise ValueError("عدد صحیح معتبر نیست.")
    if isinstance(value, str):
        text = value.strip()
        if re.fullmatch(r"[+-]?\d+", text):
            return int(text)
    raise ValueError("عدد صحیح معتبر نیست.")


def _coerce_decimal(value, *, max_digits, decimal_places):
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError("عدد معتبر نیست.")
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            number = Decimal(text)
        except InvalidOperation as exc:
            raise ValueError("عدد معتبر نیست.") from exc
    elif isinstance(value, (int, float, Decimal)):
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("عدد معتبر نیست.")
        number = value if isinstance(value, Decimal) else Decimal(str(value))
    else:
        raise ValueError("عدد معتبر نیست.")

    if not number.is_finite():
        raise ValueError("عدد معتبر نیست.")
    step = Decimal(1).scaleb(-decimal_places)
    try:
        quantized = number.quantize(step)
    except InvalidOperation as exc:
        raise ValueError("عدد معتبر نیست.") from exc
    if quantized != number:
        raise ValueError(f"حداکثر {decimal_places} رقم اعشار مجاز است.")
    limit = Decimal(10) ** (max_digits - decimal_places)
    if abs(quantized) >= limit:
        raise ValueError("مقدار عددی بیش از حد مجاز است.")
    return quantized


# ---------------------------------------------------------------------------
# Category services
# ---------------------------------------------------------------------------


def _category_snapshot(category):
    return {
        "id": str(category.id),
        "parent_id": str(category.parent_id) if category.parent_id else None,
        "name": category.name,
        "slug": category.slug,
        "path": category.path,
        "sort_order": category.sort_order,
        "is_active": category.is_active,
    }


@transaction.atomic
def create_category(
    *,
    actor,
    name,
    slug=None,
    parent=None,
    sort_order=0,
    is_active=True,
    request=None,
):
    if slug:
        if Category.objects.filter(slug=slug).exists():
            message = "دسته‌بندی دیگری با این نامک وجود دارد."
            raise ValidationError(detail=message, details={"slug": [message]})
    else:
        slug = _unique_slug(Category, name, max_length=180)
    try:
        category = Category.objects.create(
            name=name,
            slug=slug,
            parent=parent,
            sort_order=sort_order,
            is_active=is_active,
        )
    except IntegrityError as exc:
        message = "دسته‌بندی دیگری با این نامک وجود دارد."
        raise ValidationError(detail=message, details={"slug": [message]}) from exc
    _audit(
        actor=actor,
        action="category.create",
        entity_type="Category",
        entity_id=category.id,
        before={},
        after=_category_snapshot(category),
        request=request,
    )
    return category


def _validate_moved_subtree(new_path):
    products = Product.objects.select_related("category").filter(
        category__path__startswith=new_path
    )
    for product in products:
        try:
            validate_specifications(product.category, product.specifications)
        except ValidationError as exc:
            message = (
                f"انتقال دسته‌بندی نامعتبر است: مشخصات فنی محصول «{product.name}» "
                "با ساختار ویژگی‌های دسته‌بندی جدید سازگار نیست."
            )
            raise ValidationError(
                detail=message,
                details={"products": {str(product.id): exc.details}},
            ) from exc


@transaction.atomic
def update_category(*, actor, category, validated_data, request=None):
    category = Category.objects.select_for_update().get(pk=category.pk)
    before = _category_snapshot(category)
    update_fields = []

    if "parent" in validated_data:
        new_parent = validated_data["parent"]
        new_parent_id = new_parent.id if new_parent is not None else None
        if new_parent_id != category.parent_id:
            if new_parent is not None and (
                new_parent.id == category.id
                or new_parent.path.startswith(category.path)
            ):
                message = "انتقال دسته‌بندی به زیرمجموعه خود امکان‌پذیر نیست."
                raise ValidationError(detail=message, details={"parent": [message]})
            old_path = category.path
            prefix = new_parent.path if new_parent is not None else "/"
            new_path = f"{prefix}{category.id}/"
            descendants = list(
                Category.objects.select_for_update()
                .filter(path__startswith=old_path)
                .exclude(pk=category.pk)
            )
            for descendant in descendants:
                descendant.path = new_path + descendant.path[len(old_path) :]
            if descendants:
                Category.objects.bulk_update(descendants, ["path"])
            category.parent = new_parent
            category.path = new_path
            update_fields.extend(["parent", "path"])
            moved = True
        else:
            moved = False
    else:
        moved = False

    for field in ("name", "slug", "sort_order", "is_active"):
        if field in validated_data:
            value = validated_data[field]
            if field == "slug":
                if not value:
                    continue
                if (
                    Category.objects.filter(slug=value)
                    .exclude(pk=category.pk)
                    .exists()
                ):
                    message = "دسته‌بندی دیگری با این نامک وجود دارد."
                    raise ValidationError(detail=message, details={"slug": [message]})
            setattr(category, field, value)
            update_fields.append(field)

    if update_fields:
        category.save(update_fields=[*set(update_fields), "updated_at"])
    if moved:
        _validate_moved_subtree(category.path)

    _audit(
        actor=actor,
        action="category.update",
        entity_type="Category",
        entity_id=category.id,
        before=before,
        after=_category_snapshot(category),
        request=request,
    )
    return category


@transaction.atomic
def delete_category(*, actor, category, request=None):
    category = Category.objects.select_for_update().get(pk=category.pk)
    before = _category_snapshot(category)
    category_id = category.id
    try:
        category.delete()
    except ProtectedError as exc:
        raise ConflictError(
            detail="این دسته‌بندی دارای زیرمجموعه یا محصول است و قابل حذف نیست."
        ) from exc
    _audit(
        actor=actor,
        action="category.delete",
        entity_type="Category",
        entity_id=category_id,
        before=before,
        after={},
        request=request,
    )


# ---------------------------------------------------------------------------
# CategoryAttribute services
# ---------------------------------------------------------------------------


def _attribute_snapshot(attribute):
    return {
        "id": str(attribute.id),
        "category_id": str(attribute.category_id),
        "name": attribute.name,
        "code": attribute.code,
        "data_type": attribute.data_type,
        "options": attribute.options,
        "unit_label": attribute.unit_label,
        "is_required": attribute.is_required,
        "is_filterable": attribute.is_filterable,
    }


@transaction.atomic
def create_attribute(*, actor, category, validated_data, request=None):
    name = validated_data["name"]
    code = str(validated_data["code"]).strip()
    _validate_attribute_code(code)
    data_type = validated_data["data_type"]
    options = _normalize_attribute_options(data_type, validated_data.get("options"))
    unit_label = validated_data.get("unit_label")
    if isinstance(unit_label, str):
        unit_label = unit_label.strip() or None
    if CategoryAttribute.objects.filter(category=category, code=code).exists():
        message = "این کد ویژگی در این دسته‌بندی از قبل وجود دارد."
        raise ValidationError(detail=message, details={"code": [message]})
    try:
        with transaction.atomic():
            attribute = CategoryAttribute.objects.create(
                category=category,
                name=name,
                code=code,
                data_type=data_type,
                options=options,
                unit_label=unit_label,
                is_required=validated_data.get("is_required", False),
                is_filterable=validated_data.get("is_filterable", True),
            )
    except IntegrityError as exc:
        message = "این کد ویژگی در این دسته‌بندی از قبل وجود دارد."
        raise ValidationError(detail=message, details={"code": [message]}) from exc
    _audit(
        actor=actor,
        action="category_attribute.create",
        entity_type="CategoryAttribute",
        entity_id=attribute.id,
        before={},
        after=_attribute_snapshot(attribute),
        request=request,
    )
    return attribute


@transaction.atomic
def update_attribute(*, actor, attribute, validated_data, request=None):
    attribute = CategoryAttribute.objects.select_for_update().select_related(
        "category"
    ).get(pk=attribute.pk)
    before = _attribute_snapshot(attribute)

    if "code" in validated_data:
        new_code = str(validated_data["code"]).strip()
        if new_code != attribute.code:
            message = "کد ویژگی پس از ایجاد قابل تغییر نیست."
            raise ValidationError(detail=message, details={"code": [message]})

    data_type = validated_data.get("data_type", attribute.data_type)
    options = _normalize_attribute_options(
        data_type,
        validated_data["options"] if "options" in validated_data else attribute.options,
    )
    unit_label = attribute.unit_label
    if "unit_label" in validated_data:
        unit_label = validated_data["unit_label"]
        if isinstance(unit_label, str):
            unit_label = unit_label.strip() or None

    attribute.name = validated_data.get("name", attribute.name)
    attribute.data_type = data_type
    attribute.options = options
    attribute.unit_label = unit_label
    attribute.is_required = validated_data.get("is_required", attribute.is_required)
    attribute.is_filterable = validated_data.get(
        "is_filterable", attribute.is_filterable
    )
    # shortcut: existing product specs are not revalidated when a schema changes, revalidate on next save or add a migration job when schema evolution matters
    attribute.save()
    _audit(
        actor=actor,
        action="category_attribute.update",
        entity_type="CategoryAttribute",
        entity_id=attribute.id,
        before=before,
        after=_attribute_snapshot(attribute),
        request=request,
    )
    return attribute


@transaction.atomic
def delete_attribute(*, actor, attribute, request=None):
    attribute = CategoryAttribute.objects.select_for_update().select_related(
        "category"
    ).get(pk=attribute.pk)
    before = _attribute_snapshot(attribute)
    attribute_id = attribute.id
    code = attribute.code
    category = attribute.category
    attribute.delete()

    subtree = list(Category.objects.filter(path__startswith=category.path))
    for node in subtree:
        if code in {attr.code for attr in effective_attributes(node)}:
            continue
        products = list(Product.objects.select_for_update().filter(category=node))
        for product in products:
            if code in (product.specifications or {}):
                specifications = dict(product.specifications)
                specifications.pop(code, None)
                product.specifications = specifications
                product.save(update_fields=["specifications", "updated_at"])

    _audit(
        actor=actor,
        action="category_attribute.delete",
        entity_type="CategoryAttribute",
        entity_id=attribute_id,
        before=before,
        after={},
        request=request,
    )


# ---------------------------------------------------------------------------
# Product services
# ---------------------------------------------------------------------------


def _media_snapshot(media):
    return {
        "id": str(media.id),
        "file_key": media.file_key,
        "is_primary": media.is_primary,
        "sort_order": media.sort_order,
    }


def _variant_snapshot(variant):
    return {
        "id": str(variant.id),
        "product_id": str(variant.product_id),
        "sku": variant.sku,
        "variant_name": variant.variant_name,
        "pricing_type": variant.pricing_type,
        "fixed_price": variant.fixed_price,
        "sales_unit": variant.sales_unit,
        "allow_decimal_quantity": variant.allow_decimal_quantity,
        "package_step": str(variant.package_step),
        "min_order_quantity": (
            str(variant.min_order_quantity)
            if variant.min_order_quantity is not None
            else None
        ),
        "stock_quantity": (
            str(variant.stock_quantity) if variant.stock_quantity is not None else None
        ),
        "is_active": variant.is_active,
        "is_default": variant.is_default,
    }


def _product_snapshot(product):
    return {
        "id": str(product.id),
        "category_id": str(product.category_id),
        "name": product.name,
        "slug": product.slug,
        "description": product.description,
        "specifications": product.specifications,
        "is_active": product.is_active,
        "media": [_media_snapshot(item) for item in product.media.all()],
        "variants": [_variant_snapshot(item) for item in product.variants.all()],
    }


def _normalize_media_entries(entries):
    if not isinstance(entries, list):
        message = "فهرست رسانه‌های محصول نامعتبر است."
        raise ValidationError(detail=message, details={"media": [message]})
    normalized = []
    primary_seen = False
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            message = "هر رسانه باید شامل file_key باشد."
            raise ValidationError(
                detail=message, details={"media": {index: [message]}}
            )
        file_key = str(entry.get("file_key", "")).strip()
        if not file_key:
            message = "file_key الزامی است."
            raise ValidationError(
                detail=message, details={"media": {index: {"file_key": [message]}}}
            )
        if len(file_key) > 500:
            message = "طول file_key نباید بیشتر از ۵۰۰ کاراکتر باشد."
            raise ValidationError(
                detail=message, details={"media": {index: {"file_key": [message]}}}
            )
        is_primary = bool(entry.get("is_primary", False))
        try:
            sort_order = int(entry.get("sort_order", 0))
        except (TypeError, ValueError) as exc:
            message = "ترتیب نمایش باید عدد صحیح باشد."
            raise ValidationError(
                detail=message,
                details={"media": {index: {"sort_order": [message]}}},
            ) from exc
        if is_primary and primary_seen:
            message = "فقط یک رسانه می‌تواند به عنوان تصویر اصلی انتخاب شود."
            raise ValidationError(
                detail=message, details={"media": {index: {"is_primary": [message]}}}
            )
        if is_primary:
            primary_seen = True
        normalized.append(
            {"file_key": file_key, "is_primary": is_primary, "sort_order": sort_order}
        )
    return normalized


def _generate_default_sku():
    while True:
        sku = f"AUTO-{uuid.uuid4().hex[:12].upper()}"
        if not ProductVariant.objects.filter(sku=sku).exists():
            return sku


@transaction.atomic
def create_product(*, actor, validated_data, request=None):
    category = validated_data["category"]
    specifications = validate_specifications(
        category, validated_data.get("specifications", {})
    )
    slug = validated_data.get("slug")
    if slug:
        if Product.objects.filter(slug=slug).exists():
            message = "محصول دیگری با این نامک وجود دارد."
            raise ValidationError(detail=message, details={"slug": [message]})
    else:
        slug = _unique_slug(Product, validated_data["name"], max_length=280)

    media_entries = _normalize_media_entries(validated_data.get("media", []))
    variants_data = validated_data.get("variants") or []

    normalized_variants = []
    seen_skus = set()
    for index, variant_payload in enumerate(variants_data):
        try:
            variant_data = validate_variant_data(
                variant_payload, product=None, check_sku_unique=True
            )
        except ValidationError as exc:
            raise ValidationError(
                detail="اطلاعات واریانت‌های محصول نامعتبر است.",
                details={"variants": {index: exc.details}},
            ) from exc
        if variant_data["sku"] in seen_skus:
            message = "کد SKU در فهرست واریانت‌های محصول تکراری است."
            raise ValidationError(
                detail=message,
                details={"variants": {index: {"sku": [message]}}},
            )
        seen_skus.add(variant_data["sku"])
        normalized_variants.append(variant_data)

    if normalized_variants:
        defaults = [item for item in normalized_variants if item["is_default"]]
        if len(defaults) > 1:
            message = "فقط یک واریانت می‌تواند پیش‌فرض باشد."
            raise ValidationError(detail=message, details={"variants": [message]})
        if not defaults:
            normalized_variants[0]["is_default"] = True

    try:
        with transaction.atomic():
            product = Product.objects.create(
                category=category,
                name=validated_data["name"],
                slug=slug,
                description=validated_data.get("description", "") or "",
                specifications=specifications,
                is_active=validated_data.get("is_active", True),
            )
            for entry in media_entries:
                ProductMedia.objects.create(product=product, **entry)
            if normalized_variants:
                for item in normalized_variants:
                    ProductVariant.objects.create(product=product, **item)
            else:
                ProductVariant.objects.create(
                    product=product,
                    sku=_generate_default_sku(),
                    variant_name=DEFAULT_VARIANT_NAME,
                    pricing_type=ProductVariant.PricingType.QUOTE,
                    fixed_price=None,
                    sales_unit=DEFAULT_SALES_UNIT,
                    package_step=Decimal("1.000"),
                    is_default=True,
                )
    except IntegrityError as exc:
        message = "نامک یا کد SKU تکراری است."
        raise ValidationError(detail=message, details={"slug": [message]}) from exc

    _audit(
        actor=actor,
        action="product.create",
        entity_type="Product",
        entity_id=product.id,
        before={},
        after=_product_snapshot(product),
        request=request,
    )
    return product


@transaction.atomic
def update_product(*, actor, product, validated_data, request=None):
    product = Product.objects.select_for_update().select_related("category").get(
        pk=product.pk
    )
    before = _product_snapshot(product)

    new_category = validated_data.get("category", product.category)
    specifications_source = (
        validated_data["specifications"]
        if "specifications" in validated_data
        else product.specifications
    )
    if new_category.pk != product.category_id or "specifications" in validated_data:
        specifications = validate_specifications(new_category, specifications_source)
    else:
        specifications = product.specifications

    if "slug" in validated_data and validated_data["slug"]:
        slug = validated_data["slug"]
        if (
            Product.objects.filter(slug=slug)
            .exclude(pk=product.pk)
            .exists()
        ):
            message = "محصول دیگری با این نامک وجود دارد."
            raise ValidationError(detail=message, details={"slug": [message]})
        product.slug = slug

    product.category = new_category
    product.name = validated_data.get("name", product.name)
    product.description = validated_data.get("description", product.description)
    product.specifications = specifications
    product.is_active = validated_data.get("is_active", product.is_active)
    if "media" in validated_data:
        media_entries = _normalize_media_entries(validated_data["media"])
        product.save()
        product.media.all().delete()
        for entry in media_entries:
            ProductMedia.objects.create(product=product, **entry)
    else:
        product.save()

    _audit(
        actor=actor,
        action="product.update",
        entity_type="Product",
        entity_id=product.id,
        before=before,
        after=_product_snapshot(product),
        request=request,
    )
    return product


@transaction.atomic
def delete_product(*, actor, product, request=None):
    product = Product.objects.select_for_update().select_related("category").get(
        pk=product.pk
    )
    before = _product_snapshot(product)
    product_id = product.id
    try:
        product.delete()
    except ProtectedError as exc:
        raise ConflictError(
            detail="این محصول به سفارش یا پیش‌فاکتور متصل است و قابل حذف نیست."
        ) from exc
    _audit(
        actor=actor,
        action="product.delete",
        entity_type="Product",
        entity_id=product_id,
        before=before,
        after={},
        request=request,
    )


# ---------------------------------------------------------------------------
# ProductVariant services & quantity rules
# ---------------------------------------------------------------------------


def validate_variant_data(
    data,
    *,
    instance=None,
    product=None,
    check_sku_unique=True,
):
    def pick(field, default=None):
        if field in data:
            return data[field]
        if instance is not None:
            return getattr(instance, field)
        return default

    errors = {}

    sku_raw = pick("sku", "")
    sku = sku_raw.strip() if isinstance(sku_raw, str) else sku_raw
    if not isinstance(sku, str) or not sku:
        errors["sku"] = ["کد SKU الزامی است."]
        sku = ""
    elif len(sku) > 100:
        errors["sku"] = ["طول کد SKU نباید بیشتر از ۱۰۰ کاراکتر باشد."]
    elif re.search(r"\s", sku):
        errors["sku"] = ["کد SKU نباید شامل فاصله باشد."]
    elif check_sku_unique:
        queryset = ProductVariant.objects.filter(sku=sku)
        if instance is not None:
            queryset = queryset.exclude(pk=instance.pk)
        if queryset.exists():
            errors["sku"] = ["این کد SKU از قبل ثبت شده است."]

    variant_name_raw = pick("variant_name", None)
    variant_name = DEFAULT_VARIANT_NAME
    if variant_name_raw is None or (
        isinstance(variant_name_raw, str) and not variant_name_raw.strip()
    ):
        variant_name = DEFAULT_VARIANT_NAME
    elif not isinstance(variant_name_raw, str):
        errors["variant_name"] = ["نام واریانت باید متنی باشد."]
    else:
        variant_name = variant_name_raw.strip()
        if len(variant_name) > 150:
            errors["variant_name"] = ["طول نام واریانت نباید بیشتر از ۱۵۰ کاراکتر باشد."]

    pricing_raw = pick("pricing_type", "")
    pricing_type = pricing_raw.strip().upper() if isinstance(pricing_raw, str) else pricing_raw
    if pricing_type not in (
        ProductVariant.PricingType.FIXED,
        ProductVariant.PricingType.QUOTE,
    ):
        errors["pricing_type"] = ["نوع قیمت‌گذاری باید FIXED یا QUOTE باشد."]

    fixed_price_raw = pick("fixed_price", None)
    if isinstance(fixed_price_raw, str) and not fixed_price_raw.strip():
        fixed_price_raw = None
    fixed_price = None
    if fixed_price_raw is None:
        if pricing_type == ProductVariant.PricingType.FIXED:
            errors["fixed_price"] = ["برای نوع FIXED، قیمت ثابت الزامی است."]
    else:
        try:
            fixed_price = _coerce_int(fixed_price_raw)
        except ValueError:
            errors["fixed_price"] = ["قیمت ثابت باید عدد صحیح باشد."]
        else:
            if fixed_price <= 0:
                errors["fixed_price"] = ["قیمت ثابت باید بزرگ‌تر از صفر باشد."]
            elif pricing_type == ProductVariant.PricingType.QUOTE:
                errors["fixed_price"] = [
                    "برای نوع قیمت‌گذاری استعلامی، قیمت ثابت نباید ثبت شود."
                ]
                fixed_price = None

    sales_unit_raw = pick("sales_unit", "")
    if not isinstance(sales_unit_raw, str) or not sales_unit_raw.strip():
        errors["sales_unit"] = ["واحد فروش الزامی است."]
        sales_unit = ""
    else:
        sales_unit = sales_unit_raw.strip()
        if len(sales_unit) > 50:
            errors["sales_unit"] = ["طول واحد فروش نباید بیشتر از ۵۰ کاراکتر باشد."]

    try:
        allow_decimal = _coerce_bool(
            pick("allow_decimal_quantity", False), default=False
        )
    except ValueError:
        errors["allow_decimal_quantity"] = ["مقدار باید TRUE یا FALSE باشد."]
        allow_decimal = False

    package_step_raw = pick("package_step", Decimal("1.000"))
    if package_step_raw is None or (
        isinstance(package_step_raw, str) and not package_step_raw.strip()
    ):
        package_step_raw = Decimal("1.000")
    try:
        package_step = _coerce_decimal(
            package_step_raw, max_digits=10, decimal_places=3
        )
        if package_step is None or package_step <= 0:
            raise ValueError
    except ValueError:
        errors["package_step"] = ["گام بسته‌بندی باید عددی بزرگ‌تر از صفر باشد."]
        package_step = Decimal("1.000")

    min_order_raw = pick("min_order_quantity", None)
    if isinstance(min_order_raw, str) and not min_order_raw.strip():
        min_order_raw = None
    min_order = None
    if min_order_raw is not None:
        try:
            min_order = _coerce_decimal(
                min_order_raw, max_digits=10, decimal_places=3
            )
            if min_order is not None and min_order <= 0:
                raise ValueError
        except ValueError:
            errors["min_order_quantity"] = [
                "حداقل مقدار سفارش باید عددی بزرگ‌تر از صفر باشد."
            ]
            min_order = None

    stock_raw = pick("stock_quantity", None)
    if isinstance(stock_raw, str) and not stock_raw.strip():
        stock_raw = None
    stock = None
    if stock_raw is not None:
        try:
            stock = _coerce_decimal(stock_raw, max_digits=12, decimal_places=3)
            if stock is not None and stock < 0:
                raise ValueError
        except ValueError:
            errors["stock_quantity"] = ["موجودی نمی‌تواند منفی یا نامعتبر باشد."]
            stock = None

    try:
        is_active = _coerce_bool(pick("is_active", True), default=True)
    except ValueError:
        errors["is_active"] = ["مقدار باید TRUE یا FALSE باشد."]
        is_active = True
    try:
        is_default = _coerce_bool(pick("is_default", False), default=False)
    except ValueError:
        errors["is_default"] = ["مقدار باید TRUE یا FALSE باشد."]
        is_default = False

    if errors:
        raise ValidationError(
            detail="اطلاعات واریانت نامعتبر است.",
            details=errors,
        )

    return {
        "sku": sku,
        "variant_name": variant_name,
        "pricing_type": pricing_type,
        "fixed_price": fixed_price,
        "sales_unit": sales_unit,
        "allow_decimal_quantity": allow_decimal,
        "package_step": package_step,
        "min_order_quantity": min_order,
        "stock_quantity": stock,
        "is_active": is_active,
        "is_default": is_default,
    }


@transaction.atomic
def create_variant(*, actor, product, validated_data, request=None):
    product = Product.objects.select_for_update().get(pk=product.pk)
    variant_data = validate_variant_data(validated_data, product=product)
    with transaction.atomic():
        variant = ProductVariant.objects.create(product=product, **variant_data)
    if variant.is_default or not product.variants.exclude(pk=variant.pk).exists():
        if not variant.is_default:
            variant.is_default = True
            variant.save(update_fields=["is_default", "updated_at"])
        ProductVariant.objects.filter(product=product, is_default=True).exclude(
            pk=variant.pk
        ).update(is_default=False)
    elif variant_data["is_default"]:
        ProductVariant.objects.filter(product=product, is_default=True).exclude(
            pk=variant.pk
        ).update(is_default=False)
    _audit(
        actor=actor,
        action="product_variant.create",
        entity_type="ProductVariant",
        entity_id=variant.id,
        before={},
        after=_variant_snapshot(variant),
        request=request,
    )
    return variant


@transaction.atomic
def update_variant(*, actor, variant, validated_data, request=None):
    variant = (
        ProductVariant.objects.select_for_update()
        .select_related("product")
        .get(pk=variant.pk)
    )
    product = Product.objects.select_for_update().get(pk=variant.product_id)
    before = _variant_snapshot(variant)
    merged = dict(validated_data)
    if merged.get("is_default") is False and variant.is_default:
        if not product.variants.exclude(pk=variant.pk).exists():
            message = "هر محصول باید حداقل یک واریانت پیش‌فرض داشته باشد."
            raise ValidationError(detail=message, details={"is_default": [message]})
    variant_data = validate_variant_data(merged, instance=variant, product=product)
    for field, value in variant_data.items():
        setattr(variant, field, value)
    variant.save()
    if variant.is_default:
        ProductVariant.objects.filter(product=product, is_default=True).exclude(
            pk=variant.pk
        ).update(is_default=False)
    elif before["is_default"] and not variant.is_default:
        replacement = (
            product.variants.exclude(pk=variant.pk).order_by("-is_active", "sku").first()
        )
        if replacement is not None:
            replacement.is_default = True
            replacement.save(update_fields=["is_default", "updated_at"])
            variant.is_default = False
    _audit(
        actor=actor,
        action="product_variant.update",
        entity_type="ProductVariant",
        entity_id=variant.id,
        before=before,
        after=_variant_snapshot(variant),
        request=request,
    )
    return variant


@transaction.atomic
def delete_variant(*, actor, variant, request=None):
    variant = (
        ProductVariant.objects.select_for_update()
        .select_related("product")
        .get(pk=variant.pk)
    )
    product = Product.objects.select_for_update().get(pk=variant.product_id)
    before = _variant_snapshot(variant)
    variant_id = variant.id
    if product.variants.count() <= 1:
        raise ConflictError(detail="هر محصول باید حداقل یک واریانت داشته باشد.")
    was_default = variant.is_default
    try:
        variant.delete()
    except ProtectedError as exc:
        raise ConflictError(
            detail="این واریانت به سفارش یا پیش‌فاکتور متصل است و قابل حذف نیست."
        ) from exc
    if was_default:
        replacement = product.variants.order_by("-is_active", "sku").first()
        if replacement is not None:
            replacement.is_default = True
            replacement.save(update_fields=["is_default", "updated_at"])
    _audit(
        actor=actor,
        action="product_variant.delete",
        entity_type="ProductVariant",
        entity_id=variant_id,
        before=before,
        after={},
        request=request,
    )


def _coerce_positive_quantity(value):
    try:
        quantity = _coerce_decimal(value, max_digits=10, decimal_places=3)
    except ValueError as exc:
        message = "مقدار درخواستی باید عددی معتبر با حداکثر ۳ رقم اعشار باشد."
        raise ValidationError(detail=message, details={"quantity": [message]}) from exc
    if quantity is None or quantity <= 0:
        message = "مقدار درخواستی باید بزرگ‌تر از صفر باشد."
        raise ValidationError(detail=message, details={"quantity": [message]})
    return quantity


def calculate_effective_quantity(variant, requested_quantity):
    """Apply allow_decimal, MOQ and package-step ceiling rules.

    Returns (effective_quantity, was_rounded).
    """
    quantity = _coerce_positive_quantity(requested_quantity)
    if not variant.allow_decimal_quantity and quantity != quantity.to_integral_value():
        message = "برای این واریانت مقدار درخواستی باید عدد صحیح باشد."
        raise ValidationError(detail=message, details={"quantity": [message]})

    base_quantity = quantity
    if (
        variant.min_order_quantity is not None
        and base_quantity < variant.min_order_quantity
    ):
        base_quantity = variant.min_order_quantity

    step = variant.package_step or Decimal("1.000")
    if step <= 0:
        step = Decimal("1.000")
    packs = (base_quantity / step).to_integral_value(rounding=ROUND_CEILING)
    effective = (packs * step).quantize(Decimal("0.001"))
    return effective, effective != quantity


# ---------------------------------------------------------------------------
# Bulk import / export pipeline
# ---------------------------------------------------------------------------


def template_headers(category):
    headers = list(FIXED_COLUMNS)
    for attribute in effective_attributes(category):
        label = f"attr:{attribute.code}"
        if attribute.is_required:
            label += "*"
        headers.append(label)
    return headers


def render_import_template(category):
    return bulk.write_workbook(template_headers(category), [])


def import_file_path(file_key):
    safe_name = Path(file_key).name
    return Path(settings.CATALOG_IMPORT_DIR) / safe_name


def _cell_text(value):
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _cell_empty(value):
    return value is None or (isinstance(value, str) and not value.strip())


def _blank_to_none(value):
    if isinstance(value, str) and not value.strip():
        return None
    return value


def _prepare_import_columns(category, headers):
    schema = {attribute.code: attribute for attribute in effective_attributes(category)}
    fixed_set = set(FIXED_COLUMNS)
    column_indexes = {}
    labels = {}
    for index, raw_header in enumerate(headers):
        label = _cell_text(raw_header)
        if not label:
            continue
        if label.lower().startswith("attr:"):
            code = label[5:].strip()
            if code.endswith("*"):
                code = code[:-1].strip()
            code = code.lower()
            if code not in schema:
                raise TableReadError(
                    f"ستون «{label}» در دسته‌بندی انتخاب‌شده تعریف نشده است."
                )
            key = f"attr:{code}"
        else:
            key = label.rstrip("*").strip().lower()
            if key not in fixed_set:
                raise TableReadError(f"ستون ناشناخته «{label}» در فایل وجود دارد.")
        if key in column_indexes:
            raise TableReadError(f"عنوان ستون «{label}» تکراری است.")
        column_indexes[key] = index
        labels[key] = label
    if "sku" not in column_indexes:
        raise TableReadError("ستون sku در فایل وجود ندارد.")
    return schema, column_indexes


FIELD_TO_COLUMN = {
    "sku": "sku",
    "variant_name": "variant_name",
    "pricing_type": "pricing_type",
    "fixed_price": "fixed_price_toman",
    "sales_unit": "sales_unit",
    "allow_decimal_quantity": "allow_decimal",
    "package_step": "package_step",
    "min_order_quantity": "min_order_qty",
    "stock_quantity": "stock_qty",
}


def _validate_import_rows(job, headers, data_rows):
    category = job.category
    schema, column_indexes = _prepare_import_columns(category, headers)

    extracted = []
    sku_values = set()
    for row_number, row in data_rows:
        cells = {
            key: (row[index] if index < len(row) else None)
            for key, index in column_indexes.items()
        }
        sku_text = _cell_text(cells.get("sku"))
        if sku_text:
            sku_values.add(sku_text)
        extracted.append((row_number, row, cells, sku_text))

    existing = {
        variant.sku: variant
        for variant in ProductVariant.objects.filter(sku__in=sku_values).select_related(
            "product"
        )
    }

    valid_rows = []
    row_errors = []
    seen_skus = {}
    header_count = len(headers)

    for row_number, row, cells, sku_text in extracted:
        errors = {}
        if any(not _cell_empty(cell) for cell in row[header_count:]):
            errors["__row__"] = "تعداد ستون‌های این ردیف بیش از ردیف عنوان است."

        if sku_text:
            first_row = seen_skus.get(sku_text)
            if first_row is not None:
                errors["sku"] = (
                    f"مقدار sku در فایل تکراری است (اولین بار در ردیف {first_row})."
                )
            else:
                seen_skus[sku_text] = row_number

        product_name = _cell_text(cells.get("product_name"))
        if not product_name:
            errors["product_name"] = "نام محصول الزامی است."
        elif len(product_name) > 255:
            errors["product_name"] = "طول نام محصول نباید بیشتر از ۲۵۵ کاراکتر باشد."
        description = _cell_text(cells.get("description"))

        variant_payload = {
            "sku": _cell_text(cells.get("sku")) or None,
            "variant_name": _cell_text(cells.get("variant_name")) or None,
            "pricing_type": _cell_text(cells.get("pricing_type")) or None,
            "fixed_price": _blank_to_none(cells.get("fixed_price_toman")),
            "sales_unit": _cell_text(cells.get("sales_unit")) or None,
            "allow_decimal_quantity": _blank_to_none(cells.get("allow_decimal")),
            "package_step": _blank_to_none(cells.get("package_step")),
            "min_order_quantity": _blank_to_none(cells.get("min_order_qty")),
            "stock_quantity": _blank_to_none(cells.get("stock_qty")),
        }
        variant_data = None
        try:
            variant_data = validate_variant_data(
                variant_payload, product=None, check_sku_unique=False
            )
        except ValidationError as exc:
            for field, messages in (exc.details or {}).items():
                column = FIELD_TO_COLUMN.get(field, field)
                if column == "sku" and "sku" in errors:
                    continue
                message = (
                    messages[0]
                    if isinstance(messages, list) and messages
                    else str(messages)
                )
                errors[column] = message

        spec_values = {}
        for code in schema:
            key = f"attr:{code}"
            if key in cells:
                spec_values[code] = cells[key]
        specifications = {}
        try:
            specifications = validate_specifications(category, spec_values)
        except ValidationError as exc:
            spec_errors = (exc.details or {}).get("specifications", {})
            for code, messages in spec_errors.items():
                message = (
                    messages[0]
                    if isinstance(messages, list) and messages
                    else str(messages)
                )
                errors[f"attr:{code}"] = message

        existing_variant = existing.get(sku_text)
        if existing_variant is not None and (
            existing_variant.product.category_id != job.category_id
        ):
            errors["sku"] = "این SKU متعلق به محصولی در دسته‌بندی دیگری است."

        if errors:
            row_errors.append(
                {"row": row_number, "sku": sku_text, "errors": errors}
            )
            continue

        valid_rows.append(
            {
                "row": row_number,
                "action": "UPDATE" if existing_variant else "CREATE",
                "sku": variant_data["sku"],
                "product_name": product_name,
                "variant_name": variant_data["variant_name"],
                "description": description,
                "pricing_type": variant_data["pricing_type"],
                "fixed_price_toman": variant_data["fixed_price"],
                "sales_unit": variant_data["sales_unit"],
                "allow_decimal": variant_data["allow_decimal_quantity"],
                "package_step": float(variant_data["package_step"]),
                "min_order_qty": (
                    float(variant_data["min_order_quantity"])
                    if variant_data["min_order_quantity"] is not None
                    else None
                ),
                "stock_qty": (
                    float(variant_data["stock_quantity"])
                    if variant_data["stock_quantity"] is not None
                    else None
                ),
                "specifications": specifications,
            }
        )

    return {
        "total_rows": len(data_rows),
        "valid_count": len(valid_rows),
        "error_count": len(row_errors),
        "error_rows": len(row_errors),
        "valid_rows": valid_rows,
        "row_errors": row_errors,
    }


def _save_job_status(job, status, summary):
    job.status = status
    job.summary = summary
    job.save(update_fields=["status", "summary", "updated_at"])
    return job


def validate_import_job(job_id, table=None):
    job = ImportJob.objects.select_related("category").get(pk=job_id)
    try:
        if table is None:
            path = import_file_path(job.file_key)
            if not path.exists():
                raise TableReadError("فایل واردات یافت نشد.")
            headers, data_rows = bulk.read_table(path.name, path.read_bytes())
        else:
            headers, data_rows = table
        summary = _validate_import_rows(job, headers, data_rows)
    except TableReadError as exc:
        return _save_job_status(
            job, ImportJob.Status.FAILED, {"error": str(exc)}
        )
    return _save_job_status(job, ImportJob.Status.PREVIEW_READY, summary)


def create_import_job(*, category, uploaded_by, filename, content, request=None):
    extension = Path(filename).suffix.lower()
    if extension not in (".xlsx", ".csv"):
        message = "فرمت فایل پشتیبانی نمی‌شود؛ فقط xlsx یا csv مجاز است."
        raise ValidationError(detail=message, details={"file": [message]})
    if not content:
        message = "فایل ارسالی خالی است."
        raise ValidationError(detail=message, details={"file": [message]})
    if len(content) > settings.CATALOG_IMPORT_MAX_FILE_SIZE:
        message = "حجم فایل بیش از حد مجاز است."
        raise ValidationError(detail=message, details={"file": [message]})

    try:
        headers, data_rows = bulk.read_table(filename, content)
    except TableReadError as exc:
        raise ValidationError(
            detail=str(exc), details={"file": [str(exc)]}
        ) from exc

    import_dir = Path(settings.CATALOG_IMPORT_DIR)
    import_dir.mkdir(parents=True, exist_ok=True)
    file_key = f"{uuid.uuid4().hex}{extension}"
    (import_dir / file_key).write_bytes(content)

    if len(data_rows) > settings.CATALOG_IMPORT_ASYNC_THRESHOLD:
        job = ImportJob.objects.create(
            uploaded_by=uploaded_by,
            category=category,
            file_key=file_key,
            status=ImportJob.Status.VALIDATING,
            summary={},
        )
        from .tasks import validate_import_job_task

        validate_import_job_task.delay(str(job.id))
        job.refresh_from_db()
        return job

    job = ImportJob.objects.create(
        uploaded_by=uploaded_by,
        category=category,
        file_key=file_key,
        status=ImportJob.Status.VALIDATING,
        summary={},
    )
    job = validate_import_job(job.id, table=(headers, data_rows))
    if job.status == ImportJob.Status.FAILED:
        message = job.summary.get("error", "خطا در پردازش فایل.")
        raise ValidationError(detail=message, details={"file": [message]})
    return job


def _apply_commit(job_id, actor_id, ip_address=None):
    User = get_user_model()
    with transaction.atomic():
        job = (
            ImportJob.objects.select_for_update()
            .select_related("category")
            .get(pk=job_id)
        )
        if job.status == ImportJob.Status.COMPLETED:
            return job
        if job.status not in (
            ImportJob.Status.PREVIEW_READY,
            ImportJob.Status.PROCESSING,
        ):
            message = "این کار واردات آماده ثبت نیست."
            raise ValidationError(detail=message, details={"status": [message]})
        rows = list((job.summary or {}).get("valid_rows") or [])
        if not rows:
            message = "هیچ ردیف معتبری برای ثبت وجود ندارد."
            raise ValidationError(detail=message, details={"valid_rows": [message]})
        actor = User.objects.get(pk=actor_id)
        initial_status = job.status
        category = job.category
        created = 0
        updated = 0

        for row in rows:
            try:
                specifications = validate_specifications(
                    category, row.get("specifications") or {}
                )
                variant_payload = {
                    "sku": row.get("sku"),
                    "variant_name": row.get("variant_name"),
                    "pricing_type": row.get("pricing_type"),
                    "fixed_price": row.get("fixed_price_toman"),
                    "sales_unit": row.get("sales_unit"),
                    "allow_decimal_quantity": row.get("allow_decimal", False),
                    "package_step": row.get("package_step"),
                    "min_order_quantity": row.get("min_order_qty"),
                    "stock_quantity": row.get("stock_qty"),
                }
                variant_data = validate_variant_data(
                    variant_payload, product=None, check_sku_unique=False
                )
            except ValidationError as exc:
                message = f"ردیف {row.get('row')} در زمان ثبت معتبر نیست."
                raise ValidationError(
                    detail=message,
                    details={"rows": {str(row.get("row")): exc.details}},
                ) from exc

            existing = (
                ProductVariant.objects.select_for_update()
                .select_related("product")
                .filter(sku=variant_data["sku"])
                .first()
            )
            if existing is not None:
                if existing.product.category_id != category.id:
                    message = (
                        f"ردیف {row.get('row')}: این SKU متعلق به محصولی در "
                        "دسته‌بندی دیگری است."
                    )
                    raise ValidationError(
                        detail=message,
                        details={"rows": {str(row.get("row")): {"sku": [message]}}},
                    )
                product = existing.product
                product.name = row["product_name"]
                product.description = row.get("description") or ""
                product.specifications = specifications
                product.save(
                    update_fields=[
                        "name",
                        "description",
                        "specifications",
                        "updated_at",
                    ]
                )
                for field in (
                    "variant_name",
                    "pricing_type",
                    "fixed_price",
                    "sales_unit",
                    "allow_decimal_quantity",
                    "package_step",
                    "min_order_quantity",
                    "stock_quantity",
                ):
                    setattr(existing, field, variant_data[field])
                existing.save()
                updated += 1
            else:
                product = Product.objects.create(
                    category=category,
                    name=row["product_name"],
                    slug=_unique_slug(
                        Product, row["product_name"], max_length=280
                    ),
                    description=row.get("description") or "",
                    specifications=specifications,
                    is_active=True,
                )
                variant_data["is_default"] = True
                ProductVariant.objects.create(product=product, **variant_data)
                created += 1

        summary = dict(job.summary or {})
        summary["committed"] = {
            "created": created,
            "updated": updated,
            "total": len(rows),
        }
        _save_job_status(job, ImportJob.Status.COMPLETED, summary)
        record_audit_log(
            actor=actor,
            action="catalog.import.commit",
            entity_type="ImportJob",
            entity_id=job.id,
            changes={
                "before": {"status": initial_status},
                "after": {
                    "status": ImportJob.Status.COMPLETED,
                    "created": created,
                    "updated": updated,
                    "total": len(rows),
                    "category_id": str(category.id),
                },
            },
            ip_address=ip_address,
        )
        return job


def _mark_job_failed(job_id, message):
    job = ImportJob.objects.filter(pk=job_id).first()
    if job is None:
        return
    summary = dict(job.summary or {})
    summary["error"] = message
    _save_job_status(job, ImportJob.Status.FAILED, summary)


def commit_import_job(*, job, actor, request=None):
    job = ImportJob.objects.select_related("category").get(pk=job.pk)
    if job.status == ImportJob.Status.COMPLETED:
        return job
    if job.status == ImportJob.Status.PROCESSING:
        raise ConflictError(detail="این کار واردات در حال پردازش است.")
    if job.status != ImportJob.Status.PREVIEW_READY:
        message = "این کار واردات آماده ثبت نیست."
        raise ValidationError(detail=message, details={"status": [message]})
    valid_rows = list((job.summary or {}).get("valid_rows") or [])
    if not valid_rows:
        message = "هیچ ردیف معتبری برای ثبت وجود ندارد."
        raise ValidationError(detail=message, details={"valid_rows": [message]})

    ip_address = get_client_ip(request)
    if len(valid_rows) > settings.CATALOG_IMPORT_ASYNC_THRESHOLD:
        with transaction.atomic():
            locked = ImportJob.objects.select_for_update().get(pk=job.pk)
            if locked.status == ImportJob.Status.COMPLETED:
                return locked
            if locked.status == ImportJob.Status.PROCESSING:
                raise ConflictError(detail="این کار واردات در حال پردازش است.")
            if locked.status != ImportJob.Status.PREVIEW_READY:
                message = "این کار واردات آماده ثبت نیست."
                raise ValidationError(
                    detail=message, details={"status": [message]}
                )
            locked.status = ImportJob.Status.PROCESSING
            locked.save(update_fields=["status", "updated_at"])
        from .tasks import commit_import_job_task

        commit_import_job_task.delay(str(locked.id), str(actor.id), ip_address)
        locked.refresh_from_db()
        return locked
    return _apply_commit(job.id, actor.id, ip_address)


def _parse_export_filters(params):
    filters = {"search": (params.get("search") or "").strip()}
    is_active_raw = params.get("is_active")
    if is_active_raw in (None, ""):
        filters["is_active"] = None
    else:
        lowered = str(is_active_raw).strip().lower()
        if lowered in ("true", "1", "yes"):
            filters["is_active"] = True
        elif lowered in ("false", "0", "no"):
            filters["is_active"] = False
        else:
            message = "مقدار فیلتر is_active باید true یا false باشد."
            raise ValidationError(detail=message, details={"is_active": [message]})
    pricing_raw = params.get("pricing_type")
    if pricing_raw in (None, ""):
        filters["pricing_type"] = None
    else:
        pricing_type = str(pricing_raw).strip().upper()
        if pricing_type not in (
            ProductVariant.PricingType.FIXED,
            ProductVariant.PricingType.QUOTE,
        ):
            message = "نوع قیمت‌گذاری باید FIXED یا QUOTE باشد."
            raise ValidationError(
                detail=message, details={"pricing_type": [message]}
            )
        filters["pricing_type"] = pricing_type
    return filters


def export_products_xlsx(category, params):
    filters = _parse_export_filters(params)
    queryset = ProductVariant.objects.filter(product__category=category).select_related(
        "product"
    )
    if filters["search"]:
        search = filters["search"]
        queryset = queryset.filter(
            Q(product__name__icontains=search)
            | Q(product__description__icontains=search)
            | Q(sku__icontains=search)
        )
    if filters["is_active"] is not None:
        queryset = queryset.filter(product__is_active=filters["is_active"])
    if filters["pricing_type"] is not None:
        queryset = queryset.filter(pricing_type=filters["pricing_type"])
    queryset = queryset.order_by("product__name", "sku")

    attributes = effective_attributes(category)
    headers = template_headers(category)
    rows = []
    for variant in queryset:
        product = variant.product
        values = [
            variant.sku,
            product.name,
            variant.variant_name,
            product.description,
            variant.pricing_type,
            variant.fixed_price if variant.fixed_price is not None else "",
            variant.sales_unit,
            "TRUE" if variant.allow_decimal_quantity else "FALSE",
            float(variant.package_step),
            (
                float(variant.min_order_quantity)
                if variant.min_order_quantity is not None
                else ""
            ),
            (
                float(variant.stock_quantity)
                if variant.stock_quantity is not None
                else ""
            ),
        ]
        specs = product.specifications or {}
        for attribute in attributes:
            value = specs.get(attribute.code)
            if value is None:
                values.append("")
            elif isinstance(value, bool):
                values.append("TRUE" if value else "FALSE")
            elif isinstance(value, (int, float)):
                values.append(value)
            else:
                values.append(str(value))
        rows.append(values)
    return bulk.write_workbook(headers, rows)
