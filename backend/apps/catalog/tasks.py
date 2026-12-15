import logging

from celery import shared_task

from . import services

logger = logging.getLogger(__name__)


@shared_task
def validate_import_job_task(job_id):
    try:
        job = services.validate_import_job(job_id)
        return str(job.id)
    except Exception:
        logger.exception("Catalog import validation failed for job %s", job_id)
        services._mark_job_failed(job_id, "خطای غیرمنتظره در اعتبارسنجی فایل.")
        raise


@shared_task
def commit_import_job_task(job_id, actor_id, ip_address=None):
    try:
        job = services._apply_commit(job_id, actor_id, ip_address)
        return str(job.id)
    except Exception:
        logger.exception("Catalog import commit failed for job %s", job_id)
        services._mark_job_failed(job_id, "خطای غیرمنتظره در ثبت فایل.")
        raise
