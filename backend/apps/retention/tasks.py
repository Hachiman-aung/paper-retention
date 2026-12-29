from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from apps.audit_logs.services import log_action
from apps.documents.models import Document
from apps.notifications.models import NotificationSetting, NotificationType
from apps.notifications.services import notify, retention_recipients
from apps.retention.models import RetentionEvent


@shared_task
def flag_retention_eligibility():
    today = timezone.localdate()
    documents = (
        Document.objects.filter(
            status=Document.Status.APPROVED,
            retention_review_date__isnull=False,
            retention_review_date__lte=today,
            legal_hold=False,
            is_deleted=False,
        )
        .exclude(
            retention_status__in=[
                Document.RetentionStatus.ELIGIBLE,
                Document.RetentionStatus.DISPOSAL_APPROVED,
                Document.RetentionStatus.CLOSED,
            ]
        )
        .select_related("department", "submitter")
    )
    flagged = 0
    for document in documents:
        document.retention_status = Document.RetentionStatus.ELIGIBLE
        document.save(update_fields=["retention_status", "updated_at"])
        RetentionEvent.objects.create(
            document=document,
            event_type=RetentionEvent.EventType.ELIGIBLE,
            reason="Retention review date reached. Disposal is not automatic.",
            new_values={"retention_status": document.retention_status},
        )
        log_action(
            action="retention.eligible",
            entity=document,
            document=document,
            details={"automatic": True, "review_date": str(document.retention_review_date)},
        )
        notify(
            retention_recipients(document),
            type_code=NotificationType.RETENTION_REVIEW,
            title=f"Retention review required - {document.reference_number}",
            message=(
                f"Document: {document.title}\n"
                f"Reference: {document.reference_number} | Department: {document.department.name}\n"
                f"Suggested retention: {document.suggested_retention_display or 'Not specified'}\n"
                "Retention review date has passed. Review before requesting disposal."
            ),
            document=document,
            dedupe_key=f"retention_review:{document.id}",
        )
        flagged += 1
    return flagged


@shared_task
def send_retention_expiry_reminders():
    config = NotificationSetting.load()
    today = timezone.localdate()
    cutoff = today + timedelta(days=config.reminder_days_before)
    documents = Document.objects.filter(
        status=Document.Status.APPROVED,
        retention_review_date__gt=today,
        retention_review_date__lte=cutoff,
        legal_hold=False,
        retention_status__in=[Document.RetentionStatus.ACTIVE, Document.RetentionStatus.EXTENDED],
        is_deleted=False,
    ).select_related("department", "submitter")
    sent = 0
    for document in documents:
        notify(
            retention_recipients(document),
            type_code=NotificationType.RETENTION_EXPIRY,
            title=f"Retention nearing expiry - {document.reference_number}",
            message=(
                f"Document: {document.title}\n"
                f"Reference: {document.reference_number}\n"
                f"Retention review date: {document.retention_review_date}\n"
                f"Suggested retention: {document.suggested_retention_display or 'Not specified'}"
            ),
            document=document,
            dedupe_key=f"retention_expiry:{document.id}:{document.retention_review_date}",
        )
        sent += 1
    return sent
