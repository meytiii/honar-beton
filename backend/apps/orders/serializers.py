from decimal import Decimal, ROUND_HALF_UP

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.billing.serializers import ContractBriefSerializer, PaymentRecordSerializer
from apps.catalog.models import ProductVariant

from . import services
from .models import CartItem, Order, OrderItem, OrderRevisionLog


class ShippingMethodField(serializers.ChoiceField):
    def to_internal_value(self, data):
        if isinstance(data, str) and data.strip().upper() == "SELF_PICKUP":
            data = Order.ShippingMethod.CUSTOMER_PICKUP
        return super().to_internal_value(data)


class CartItemSerializer(serializers.ModelSerializer):
    variant_id = serializers.UUIDField(read_only=True)
    product_name = serializers.SerializerMethodField()
    variant_name = serializers.CharField(
        source="variant.variant_name", read_only=True
    )
    sku = serializers.CharField(source="variant.sku", read_only=True)
    sales_unit = serializers.CharField(source="variant.sales_unit", read_only=True)
    pricing_type = serializers.CharField(
        source="variant.pricing_type", read_only=True
    )
    quote_item_id = serializers.UUIDField(read_only=True, allow_null=True)
    quote_status = serializers.SerializerMethodField()
    quote_expires_at = serializers.SerializerMethodField()
    is_quote = serializers.SerializerMethodField()
    line_total = serializers.SerializerMethodField()

    class Meta:
        model = CartItem
        fields = [
            "id",
            "variant_id",
            "product_name",
            "variant_name",
            "sku",
            "sales_unit",
            "pricing_type",
            "requested_quantity",
            "effective_quantity",
            "unit_price_snapshot",
            "quote_item_id",
            "quote_status",
            "quote_expires_at",
            "is_quote",
            "line_total",
        ]
        read_only_fields = fields

    def get_product_name(self, obj) -> str:
        return obj.variant.product.name if obj.variant_id else ""

    def get_quote_status(self, obj) -> str | None:
        if obj.quote_item_id is None or obj.quote_item is None:
            return None
        return obj.quote_item.status

    def get_quote_expires_at(self, obj) -> str | None:
        if obj.quote_item_id is None or obj.quote_item is None:
            return None
        expires_at = obj.quote_item.expires_at
        return expires_at.isoformat() if expires_at else None

    def get_is_quote(self, obj) -> bool:
        return obj.quote_item_id is not None

    def get_line_total(self, obj) -> int | None:
        if obj.unit_price_snapshot is None:
            return None
        value = (
            Decimal(obj.effective_quantity) * Decimal(int(obj.unit_price_snapshot))
        ).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        return int(value)


class CartResponseSerializer(serializers.Serializer):
    items = CartItemSerializer(many=True)
    price_updated = serializers.BooleanField()
    updated_items = serializers.ListField(child=serializers.JSONField())
    can_checkout = serializers.BooleanField()
    checkout_blockers = serializers.ListField(child=serializers.CharField())
    items_subtotal = serializers.IntegerField()


class CartItemAddSerializer(serializers.Serializer):
    variant_id = serializers.PrimaryKeyRelatedField(
        queryset=ProductVariant.objects.all(),
        source="variant",
    )
    quantity = serializers.DecimalField(max_digits=10, decimal_places=3)


class CartItemQuantityUpdateSerializer(serializers.Serializer):
    quantity = serializers.DecimalField(max_digits=10, decimal_places=3)


class CartItemMutationResponseSerializer(serializers.Serializer):
    item = CartItemSerializer()
    was_rounded = serializers.BooleanField()
    effective_quantity = serializers.DecimalField(max_digits=10, decimal_places=3)


class OrderShippingAddressSerializer(serializers.Serializer):
    Province = serializers.CharField(required=False, allow_blank=True)
    City = serializers.CharField(required=False, allow_blank=True)
    Street = serializers.CharField(required=False, allow_blank=True)
    PostalCode = serializers.CharField(required=False, allow_blank=True)
    Coordinates = serializers.JSONField(required=False, allow_null=True)
    ReceiverName = serializers.CharField(required=False, allow_blank=True)
    ReceiverPhone = serializers.CharField(required=False, allow_blank=True)


@extend_schema_field(OrderShippingAddressSerializer)
class ShippingAddressField(serializers.JSONField):
    pass


class OrderCreateSerializer(serializers.Serializer):
    shipping_method = ShippingMethodField(choices=Order.ShippingMethod.choices)
    shipping_address = ShippingAddressField(
        required=False, allow_null=True, default=dict
    )

    def validate(self, attrs):
        address = attrs.get("shipping_address") or {}
        if not isinstance(address, dict):
            raise serializers.ValidationError(
                {"shipping_address": ["آدرس ارسال باید به صورت شیء باشد."]}
            )
        if (
            attrs.get("shipping_method") == Order.ShippingMethod.COMPANY_DELIVERY
            and not address
        ):
            raise serializers.ValidationError(
                {
                    "shipping_address": [
                        "برای ارسال با شرکت، آدرس ارسال الزامی است."
                    ]
                }
            )
        attrs["shipping_address"] = (
            address
            if attrs.get("shipping_method") == Order.ShippingMethod.COMPANY_DELIVERY
            else {}
        )
        return attrs


class OrderItemSerializer(serializers.ModelSerializer):
    variant_id = serializers.UUIDField(read_only=True)
    source_quote_item_id = serializers.UUIDField(
        read_only=True, allow_null=True
    )

    class Meta:
        model = OrderItem
        fields = [
            "id",
            "variant_id",
            "product_name_snapshot",
            "variant_name_snapshot",
            "sku_snapshot",
            "sales_unit_snapshot",
            "pricing_source",
            "source_quote_item_id",
            "quote_expires_at",
            "quantity",
            "unit_price",
            "line_total",
        ]
        read_only_fields = fields


class OrderRevisionSerializer(serializers.ModelSerializer):
    edited_by = serializers.UUIDField(source="edited_by_id", read_only=True)

    class Meta:
        model = OrderRevisionLog
        fields = [
            "id",
            "edited_by",
            "reason",
            "previous_snapshot",
            "new_snapshot",
            "created_at",
        ]
        read_only_fields = fields


class OrderListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = [
            "id",
            "order_number",
            "status",
            "shipping_method",
            "shipping_cost",
            "items_subtotal",
            "total_amount",
            "deposit_amount",
            "paid_amount",
            "remaining_balance",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class OrderDetailSerializer(OrderListSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    revisions = OrderRevisionSerializer(
        source="revision_logs", many=True, read_only=True
    )
    contract = ContractBriefSerializer(read_only=True, allow_null=True)
    payments = PaymentRecordSerializer(many=True, read_only=True)
    quote_expiration_warnings = serializers.SerializerMethodField()
    quote_locked_for_deposit = serializers.SerializerMethodField()

    class Meta(OrderListSerializer.Meta):
        model = Order
        fields = OrderListSerializer.Meta.fields + [
            "shipping_address",
            "shipping_note",
            "items",
            "revisions",
            "contract",
            "payments",
            "quote_expiration_warnings",
            "quote_locked_for_deposit",
        ]
        read_only_fields = fields

    def get_quote_expiration_warnings(self, obj) -> list[str]:
        return services.order_quote_blockers(obj)

    def get_quote_locked_for_deposit(self, obj) -> bool:
        return bool(services.order_quote_blockers(obj))


class AdminOrderSetShippingSerializer(serializers.Serializer):
    shipping_cost = serializers.IntegerField(min_value=0)
    shipping_note = serializers.CharField(
        required=False, allow_blank=True, allow_null=True
    )


class AdminOrderStatusSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=[
            (Order.Status.COMPLETED, "تکمیل‌شده"),
            (Order.Status.CANCELLED, "لغوشده"),
        ]
    )


class RevisionItemUpdateSerializer(serializers.Serializer):
    item_id = serializers.UUIDField()
    quantity = serializers.DecimalField(max_digits=10, decimal_places=3)


class RevisionAddItemSerializer(serializers.Serializer):
    variant_id = serializers.PrimaryKeyRelatedField(
        queryset=ProductVariant.objects.all(),
        source="variant",
    )
    quantity = serializers.DecimalField(max_digits=10, decimal_places=3)


class OrderRevisionRequestSerializer(serializers.Serializer):
    reason = serializers.CharField(allow_blank=False)
    items = RevisionItemUpdateSerializer(many=True, required=False, default=list)
    add_items = RevisionAddItemSerializer(
        many=True, required=False, default=list
    )
    remove_item_ids = serializers.ListField(
        child=serializers.UUIDField(), required=False, default=list
    )

    def validate(self, attrs):
        if not (
            attrs.get("items")
            or attrs.get("add_items")
            or attrs.get("remove_item_ids")
        ):
            raise serializers.ValidationError(
                {"non_field_errors": ["حداقل یک تغییر برای ویرایش سفارش الزامی است."]}
            )
        return attrs
