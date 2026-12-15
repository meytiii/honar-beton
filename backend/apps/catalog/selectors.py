from django.db.models import Prefetch, Q

from apps.core.exceptions import NotFoundError, ValidationError

from . import services
from .models import Category, CategoryAttribute, Product, ProductVariant


def category_tree(active_only=True):
    queryset = Category.objects.all()
    if active_only:
        queryset = queryset.filter(is_active=True)
    categories = list(queryset.order_by("sort_order", "name", "id"))
    by_id = {category.id: category for category in categories}
    for category in categories:
        category.tree_children = []
    roots = []
    for category in categories:
        if category.parent_id is None:
            roots.append(category)
        elif category.parent_id in by_id:
            by_id[category.parent_id].tree_children.append(category)
    return roots


def _product_queryset():
    return (
        Product.objects.filter(is_active=True)
        .select_related("category")
        .prefetch_related(
            "media",
            Prefetch(
                "variants",
                queryset=ProductVariant.objects.filter(is_active=True).order_by(
                    "-is_default", "sku"
                ),
            ),
        )
    )


def list_public_products(params):
    queryset = _product_queryset()
    category = None

    category_slug = (params.get("category") or "").strip()
    if category_slug:
        category = Category.objects.filter(slug=category_slug).first()
        if category is None:
            message = "دسته‌بندی مورد نظر یافت نشد."
            raise ValidationError(detail=message, details={"category": [message]})
        queryset = queryset.filter(category__path__startswith=category.path)

    search = (params.get("search") or "").strip()
    if search:
        queryset = queryset.filter(
            Q(name__icontains=search)
            | Q(description__icontains=search)
            | Q(variants__sku__icontains=search)
        ).distinct()

    pricing_raw = (params.get("pricing_type") or "").strip().upper()
    if pricing_raw:
        if pricing_raw not in (
            ProductVariant.PricingType.FIXED,
            ProductVariant.PricingType.QUOTE,
        ):
            message = "نوع قیمت‌گذاری باید FIXED یا QUOTE باشد."
            raise ValidationError(
                detail=message, details={"pricing_type": [message]}
            )
        queryset = queryset.filter(
            variants__is_active=True,
            variants__pricing_type=pricing_raw,
        ).distinct()

    schema = None
    if category is not None:
        schema = {
            attribute.code: attribute
            for attribute in services.effective_attributes(category)
        }

    for key, raw_value in params.items():
        if not key.startswith("attr_"):
            continue
        code = key[5:]
        if (
            not code
            or not services.ATTRIBUTE_CODE_RE.match(code)
            or code in services.RESERVED_ATTRIBUTE_CODES
        ):
            message = f"نام ویژگی فیلتر «{key}» نامعتبر است."
            raise ValidationError(detail=message, details={key: [message]})
        if schema is not None:
            attribute = schema.get(code)
        else:
            attribute = (
                CategoryAttribute.objects.filter(code=code).order_by("code").first()
            )
        if attribute is None:
            message = f"ویژگی فیلتر «{code}» تعریف نشده است."
            raise ValidationError(detail=message, details={key: [message]})
        if not attribute.is_filterable:
            message = f"ویژگی «{attribute.name}» قابل فیلتر نیست."
            raise ValidationError(detail=message, details={key: [message]})
        try:
            value = services._coerce_spec_value(attribute, raw_value)
        except ValueError as exc:
            message = str(exc)
            raise ValidationError(detail=message, details={key: [message]}) from exc
        queryset = queryset.filter(**{f"specifications__{code}": value})

    return queryset.order_by("-created_at", "id")


def get_public_product(slug):
    product = _product_queryset().filter(slug=slug).first()
    if product is None:
        raise NotFoundError(detail="محصول مورد نظر یافت نشد.")
    return product


def _value_sort_key(value):
    if isinstance(value, bool):
        return (0, int(value), "")
    if isinstance(value, (int, float)):
        return (1, float(value), "")
    return (2, 0, str(value))


def category_filters(slug):
    category = Category.objects.filter(slug=slug, is_active=True).first()
    if category is None:
        raise NotFoundError(detail="دسته‌بندی مورد نظر یافت نشد.")

    attributes = [
        attribute
        for attribute in services.effective_attributes(category)
        if attribute.is_filterable
    ]
    values = {attribute.code: set() for attribute in attributes}
    specifications = Product.objects.filter(
        is_active=True,
        category__path__startswith=category.path,
    ).values_list("specifications", flat=True)

    for specs in specifications:
        if not isinstance(specs, dict):
            continue
        for code in values:
            value = specs.get(code)
            if value is None or value == "":
                continue
            try:
                values[code].add(value)
            except TypeError:
                continue

    return [
        {
            "code": attribute.code,
            "name": attribute.name,
            "data_type": attribute.data_type,
            "unit_label": attribute.unit_label,
            "options": attribute.options,
            "values": sorted(
                values[attribute.code],
                key=_value_sort_key,
            ),
        }
        for attribute in attributes
    ]
