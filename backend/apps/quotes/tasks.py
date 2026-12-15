from celery import shared_task

from . import services


@shared_task
def expire_overdue_quotes_task():
    return services.expire_overdue_quote_items()
