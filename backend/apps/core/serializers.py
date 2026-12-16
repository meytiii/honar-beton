from rest_framework import serializers

from .models import SystemSetting


class SystemSettingSerializer(serializers.ModelSerializer):
    default_quote_validity_hours = serializers.IntegerField(min_value=1)
    deposit_percentage = serializers.DecimalField(
        max_digits=5, decimal_places=2, min_value=0
    )
    max_active_specialist_requests_per_user = serializers.IntegerField(min_value=1)

    class Meta:
        model = SystemSetting
        fields = [
            "id",
            "default_quote_validity_hours",
            "deposit_percentage",
            "max_active_specialist_requests_per_user",
            "contract_template_html",
            "updated_at",
        ]
        read_only_fields = ["id", "updated_at"]
