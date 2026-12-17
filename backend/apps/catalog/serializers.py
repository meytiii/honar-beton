from rest_framework import serializers

from .models import (
    Category,
    CategoryAttribute,
    ImportJob,
    Product,
    ProductMedia,
    ProductVariant,
)


class CategoryBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug"]
        read_only_fields = fields


class CategoryTreeSerializer(serializers.ModelSerializer):
    children = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ["id", "name", "slug", "sort_order", "children"]
        read_only_fields = fields

    def get_children(self, obj) -> list[dict]:
        children = getattr(obj, "tree_children", [])
        return CategoryTreeSerializer(children, many=True).data


class CategoryFilterSerializer(serializers.Serializer):
    code = serializers.CharField()
    name = serializers.CharField()
    data_type = serializers.ChoiceField(choices=CategoryAttribute.DataType.choices)
    unit_label = serializers.CharField(allow_null=True)
    options = serializers.JSONField(allow_null=True)
    values = serializers.ListField(child=serializers.JSONField())


class ProductMediaSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductMedia
        fields = ["id", "file_key", "is_primary", "sort_order"]
        read_only_fields = fields


class ProductVariantPublicSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductVariant
        fields = [
            "id",
            "sku",
            "variant_name",
            "pricing_type",
            "fixed_price",
            "sales_unit",
            "allow_decimal_quantity",
            "package_step",
            "min_order_quantity",
            "stock_quantity",
            "is_default",
        ]
        read_only_fields = fields


class PublicProductSerializer(serializers.ModelSerializer):
    category = CategoryBriefSerializer(read_only=True)
    media = ProductMediaSerializer(many=True, read_only=True)
    variants = ProductVariantPublicSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "category",
            "name",
            "slug",
            "description",
            "specifications",
            "media",
            "variants",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class PaginatedPublicProductSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    next = serializers.CharField(allow_null=True)
    previous = serializers.CharField(allow_null=True)
    results = PublicProductSerializer(many=True)


class AdminCategorySerializer(serializers.ModelSerializer):
    parent = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(),
        allow_null=True,
        required=False,
    )

    class Meta:
        model = Category
        fields = [
            "id",
            "parent",
            "name",
            "slug",
            "path",
            "sort_order",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "path", "created_at", "updated_at"]
        extra_kwargs = {
            "slug": {"required": False},
            "sort_order": {"required": False},
            "is_active": {"required": False},
        }
        validators = []


class AdminCategoryAttributeSerializer(serializers.ModelSerializer):
    class Meta:
        model = CategoryAttribute
        fields = [
            "id",
            "category",
            "name",
            "code",
            "data_type",
            "options",
            "unit_label",
            "is_required",
            "is_filterable",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "category", "created_at", "updated_at"]
        extra_kwargs = {
            "options": {"required": False, "allow_null": True},
            "unit_label": {
                "required": False,
                "allow_null": True,
                "allow_blank": True,
            },
            "is_required": {"required": False},
            "is_filterable": {"required": False},
        }
        validators = []


class ProductMediaWriteSerializer(serializers.Serializer):
    file_key = serializers.CharField(max_length=500)
    is_primary = serializers.BooleanField(required=False, default=False)
    sort_order = serializers.IntegerField(required=False, default=0)


class AdminProductVariantSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductVariant
        fields = [
            "id",
            "product",
            "sku",
            "variant_name",
            "pricing_type",
            "fixed_price",
            "sales_unit",
            "allow_decimal_quantity",
            "package_step",
            "min_order_quantity",
            "stock_quantity",
            "is_active",
            "is_default",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class AdminVariantWriteSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductVariant
        fields = [
            "sku",
            "variant_name",
            "pricing_type",
            "fixed_price",
            "sales_unit",
            "allow_decimal_quantity",
            "package_step",
            "min_order_quantity",
            "stock_quantity",
            "is_active",
            "is_default",
        ]
        extra_kwargs = {
            "variant_name": {"required": False, "allow_blank": True},
            "fixed_price": {"required": False, "allow_null": True},
            "allow_decimal_quantity": {"required": False},
            "package_step": {"required": False},
            "min_order_quantity": {"required": False, "allow_null": True},
            "stock_quantity": {"required": False, "allow_null": True},
            "is_active": {"required": False},
            "is_default": {"required": False},
        }
        validators = []


class AdminProductWriteSerializer(serializers.Serializer):
    category = serializers.PrimaryKeyRelatedField(queryset=Category.objects.all())
    name = serializers.CharField(max_length=255)
    slug = serializers.SlugField(
        max_length=280,
        allow_unicode=True,
        required=False,
    )
    description = serializers.CharField(
        allow_blank=True, required=False, default=""
    )
    specifications = serializers.JSONField(required=False, default=dict)
    is_active = serializers.BooleanField(required=False, default=True)
    media = ProductMediaWriteSerializer(many=True, required=False)


class AdminProductCreateSerializer(AdminProductWriteSerializer):
    variants = AdminVariantWriteSerializer(many=True, required=False)


class AdminProductSerializer(serializers.ModelSerializer):
    category = CategoryBriefSerializer(read_only=True)
    media = ProductMediaSerializer(many=True, read_only=True)
    variants = AdminProductVariantSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "category",
            "name",
            "slug",
            "description",
            "specifications",
            "is_active",
            "media",
            "variants",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class ImportJobSerializer(serializers.ModelSerializer):
    category = CategoryBriefSerializer(read_only=True)

    class Meta:
        model = ImportJob
        fields = [
            "id",
            "category",
            "uploaded_by",
            "file_key",
            "status",
            "summary",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class ImportUploadSerializer(serializers.Serializer):
    file = serializers.FileField()
