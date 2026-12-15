from rest_framework import serializers

from apps.catalog.models import ProductVariant

from .models import QuoteRequest, QuoteRequestItem


class QuoteSubmitItemSerializer(serializers.Serializer):
    variant_id = serializers.PrimaryKeyRelatedField(
        queryset=ProductVariant.objects.all(),
        source="variant",
    )
    quantity = serializers.DecimalField(max_digits=10, decimal_places=3)


class QuoteSubmitSerializer(serializers.Serializer):
    items = QuoteSubmitItemSerializer(many=True, allow_empty=False)
    customer_note = serializers.CharField(
        required=False, allow_blank=True, allow_null=True
    )


class QuoteItemReadSerializer(serializers.ModelSerializer):
    quote_request_id = serializers.UUIDField(read_only=True)
    variant_id = serializers.UUIDField(read_only=True)
    product_name = serializers.CharField(
        source="variant.product.name", read_only=True
    )
    variant_name = serializers.CharField(
        source="variant.variant_name", read_only=True
    )
    sku = serializers.CharField(source="variant.sku", read_only=True)
    sales_unit = serializers.CharField(source="variant.sales_unit", read_only=True)
    pricing_type = serializers.CharField(
        source="variant.pricing_type", read_only=True
    )
    quoted_by = serializers.UUIDField(
        source="quoted_by_id", allow_null=True, read_only=True
    )
    quote_request_status = serializers.SerializerMethodField()

    class Meta:
        model = QuoteRequestItem
        fields = [
            "id",
            "quote_request_id",
            "variant_id",
            "product_name",
            "variant_name",
            "sku",
            "sales_unit",
            "pricing_type",
            "quantity",
            "status",
            "quoted_unit_price",
            "admin_note",
            "quoted_by",
            "quoted_at",
            "expires_at",
            "quote_request_status",
        ]
        read_only_fields = fields

    def get_quote_request_status(self, obj) -> str:
        return obj.quote_request.status


class QuoteRequestSerializer(serializers.ModelSerializer):
    items = QuoteItemReadSerializer(many=True, read_only=True)

    class Meta:
        model = QuoteRequest
        fields = [
            "id",
            "tracking_code",
            "status",
            "customer_note",
            "items",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class AdminQuoteUserSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    phone_number = serializers.CharField(read_only=True)
    full_name = serializers.CharField(read_only=True, allow_null=True)


class AdminQuoteRequestSerializer(QuoteRequestSerializer):
    user = AdminQuoteUserSerializer(read_only=True)

    class Meta(QuoteRequestSerializer.Meta):
        model = QuoteRequest
        fields = QuoteRequestSerializer.Meta.fields + ["user"]
        read_only_fields = fields


class QuoteItemRespondSerializer(serializers.Serializer):
    quoted_unit_price = serializers.IntegerField(min_value=1)
    validity_hours = serializers.IntegerField(
        min_value=1, max_value=8760, required=False
    )
    admin_note = serializers.CharField(
        required=False, allow_blank=True, allow_null=True
    )


class QuoteDecisionSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["ACCEPT", "REJECT"])
