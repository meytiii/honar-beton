from django.conf import settings
from django.db import transaction

from .models import SystemSetting


def get_effective_max_active_requests():
    configured = getattr(settings, "MAX_ACTIVE_SPECIALIST_REQUESTS_PER_USER", 0)
    try:
        configured_value = int(configured)
    except (TypeError, ValueError):
        configured_value = 0
    if configured_value > 0:
        return configured_value
    return int(SystemSetting.get_solo().max_active_specialist_requests_per_user)


def _snapshot(setting):
    return {
        "default_quote_validity_hours": int(setting.default_quote_validity_hours),
        "deposit_percentage": str(setting.deposit_percentage),
        "max_active_specialist_requests_per_user": int(
            setting.max_active_specialist_requests_per_user
        ),
        "contract_template_html": setting.contract_template_html,
    }


def update_system_settings(*, actor, data, request=None):
    from apps.accounts.services import get_client_ip, record_audit_log

    with transaction.atomic():
        setting = (
            SystemSetting.objects.select_for_update()
            .filter(pk=SystemSetting.SINGLETON_ID)
            .first()
        )
        if setting is None:
            setting = SystemSetting.objects.create(pk=SystemSetting.SINGLETON_ID)
        before = _snapshot(setting)
        for field in (
            "default_quote_validity_hours",
            "deposit_percentage",
            "max_active_specialist_requests_per_user",
            "contract_template_html",
        ):
            if field in data:
                setattr(setting, field, data[field])
        setting.save()
        after = _snapshot(setting)
        record_audit_log(
            actor=actor,
            action="system_setting.update",
            entity_type="SystemSetting",
            entity_id=setting.id,
            changes={"before": before, "after": after},
            ip_address=get_client_ip(request),
        )
        return setting
