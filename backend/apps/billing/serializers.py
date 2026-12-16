from rest_framework import serializers

from .models import ContractSnapshot, PaymentRecord


class ContractBriefSerializer(serializers.ModelSerializer):
    order_number = serializers.CharField(
        source="order.order_number", read_only=True
    )
    accepted_by = serializers.UUIDField(source="accepted_by_id", read_only=True)

    class Meta:
        model = ContractSnapshot
        fields = [
            "id",
            "order_number",
            "contract_total_snapshot",
            "deposit_amount_snapshot",
            "accepted_by",
            "accepted_at",
        ]
        read_only_fields = fields


class ContractSnapshotSerializer(serializers.ModelSerializer):
    order_number = serializers.CharField(
        source="order.order_number", read_only=True
    )
    accepted_by = serializers.UUIDField(source="accepted_by_id", read_only=True)

    class Meta:
        model = ContractSnapshot
        fields = [
            "id",
            "order_number",
            "rendered_content_html",
            "contract_data",
            "contract_total_snapshot",
            "deposit_amount_snapshot",
            "accepted_by",
            "accepted_at",
            "acceptor_ip",
            "acceptor_user_agent",
        ]
        read_only_fields = fields


class ContractResponseSerializer(serializers.Serializer):
    contract = ContractSnapshotSerializer()
    export_url = serializers.CharField(allow_null=True)
    export_expires_in = serializers.IntegerField(allow_null=True)


class ContractPreviewSerializer(serializers.Serializer):
    order_number = serializers.CharField()
    html = serializers.CharField()
    contract_data = serializers.JSONField()


class ContractExportSerializer(serializers.Serializer):
    contract_id = serializers.UUIDField()
    url = serializers.CharField()
    expires_in = serializers.IntegerField()


class DepositInitiationResponseSerializer(serializers.Serializer):
    payment_id = serializers.UUIDField()
    order_number = serializers.CharField()
    amount = serializers.IntegerField()
    status = serializers.CharField()
    gateway_name = serializers.CharField()
    authority = serializers.CharField()
    redirect_url = serializers.CharField()
    created = serializers.BooleanField()


class GatewayCallbackResponseSerializer(serializers.Serializer):
    success = serializers.BooleanField()
    already_processed = serializers.BooleanField()
    already_verified = serializers.BooleanField()
    payment_id = serializers.UUIDField()
    payment_status = serializers.CharField()
    authority = serializers.CharField()
    reference_number = serializers.CharField(allow_null=True)
    amount = serializers.IntegerField()
    order_number = serializers.CharField()
    order_status = serializers.CharField()
    paid_amount = serializers.IntegerField()
    remaining_balance = serializers.IntegerField()


class PaymentRecordSerializer(serializers.ModelSerializer):
    order_number = serializers.SerializerMethodField()
    has_attachment = serializers.SerializerMethodField()

    class Meta:
        model = PaymentRecord
        fields = [
            "id",
            "order_number",
            "payment_type",
            "status",
            "amount",
            "gateway_name",
            "reference_number",
            "check_due_date",
            "notes",
            "paid_at",
            "created_at",
            "has_attachment",
        ]
        read_only_fields = fields

    def get_order_number(self, obj) -> str:
        return obj.order.order_number

    def get_has_attachment(self, obj) -> bool:
        return bool(obj.attachment_key)


class PaymentHistorySerializer(serializers.Serializer):
    order_number = serializers.CharField()
    status = serializers.CharField()
    items_subtotal = serializers.IntegerField()
    shipping_cost = serializers.IntegerField()
    total_amount = serializers.IntegerField()
    deposit_amount = serializers.IntegerField()
    paid_amount = serializers.IntegerField()
    remaining_balance = serializers.IntegerField()
    payments = PaymentRecordSerializer(many=True)


class AdminManualPaymentCreateSerializer(serializers.Serializer):
    payment_type = serializers.ChoiceField(
        choices=PaymentRecord.MANUAL_TYPES
    )
    amount = serializers.IntegerField(min_value=1)
    paid_at = serializers.DateTimeField(required=False, allow_null=True)
    reference_number = serializers.CharField(
        required=False, allow_blank=True, allow_null=True, max_length=150
    )
    check_due_date = serializers.DateField(required=False, allow_null=True)
    status = serializers.ChoiceField(
        choices=[
            PaymentRecord.Status.PENDING,
            PaymentRecord.Status.VERIFIED,
        ],
        required=False,
        allow_null=True,
    )
    notes = serializers.CharField(
        required=False, allow_blank=True, allow_null=True
    )
    attachment = serializers.FileField(required=False, allow_null=True)


class AdminPaymentStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(
        choices=[
            (PaymentRecord.Status.PENDING, "در انتظار"),
            (PaymentRecord.Status.VERIFIED, "تأییدشده"),
            (PaymentRecord.Status.BOUNCED, "برگشتی"),
            ("CLEARED", "تسویه‌شده (معادل VERIFIED)"),
        ]
    )


class PaymentReceiptUrlSerializer(serializers.Serializer):
    payment_id = serializers.UUIDField()
    url = serializers.CharField()
    expires_in = serializers.IntegerField()


class FinancialOrderSummarySerializer(serializers.Serializer):
    count = serializers.IntegerField()
    cancelled_count = serializers.IntegerField()
    total_contract_amount = serializers.IntegerField()
    total_paid_amount = serializers.IntegerField()
    total_remaining_balance = serializers.IntegerField()


class PaymentTypeSummarySerializer(serializers.Serializer):
    payment_type = serializers.CharField()
    count = serializers.IntegerField()
    total_amount = serializers.IntegerField()
    verified_amount = serializers.IntegerField()


class PaymentStatusSummarySerializer(serializers.Serializer):
    status = serializers.CharField()
    count = serializers.IntegerField()
    total_amount = serializers.IntegerField()


class FinancialPaymentSummarySerializer(serializers.Serializer):
    verified_total = serializers.IntegerField()
    pending_total = serializers.IntegerField()
    bounced_total = serializers.IntegerField()
    failed_total = serializers.IntegerField()
    by_type = PaymentTypeSummarySerializer(many=True)
    by_status = PaymentStatusSummarySerializer(many=True)


class FinancialOverviewSerializer(serializers.Serializer):
    orders = FinancialOrderSummarySerializer()
    payments = FinancialPaymentSummarySerializer()
