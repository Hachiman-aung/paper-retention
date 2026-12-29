import os

from celery import Celery
from celery.schedules import crontab

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

app = Celery("docuflow")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

app.conf.beat_schedule = {
    "flag-retention-eligibility-daily": {
        "task": "apps.retention.tasks.flag_retention_eligibility",
        "schedule": crontab(hour=2, minute=0),
    },
    "retention-expiry-reminders-daily": {
        "task": "apps.retention.tasks.send_retention_expiry_reminders",
        "schedule": crontab(hour=2, minute=15),
    },
    "overdue-approval-escalations-daily": {
        "task": "apps.approvals.tasks.escalate_overdue_approvals",
        "schedule": crontab(hour=2, minute=30),
    },
}
