from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.audit_logs.services import client_ip, log_action
from apps.disposal.models import DestructionRecord, DisposalRequest
from apps.documents.models import Document
from apps.notifications.models import NotificationType
from apps.notifications.services import admins, notify, users_with_permission


def is_eligible(document):
    return (
        document.status == Document.Status.APPROVED
        and not document.legal_hold
        and document.retention_review_date is not None
        and document.retention_review_date <= timezone.localdate()
        and document.retention_status
        in [
            Document.RetentionStatus.ACTIVE,
            Document.RetentionStatus.EXTENDED,
            Document.RetentionStatus.ELIGIBLE,
        ]
    )


@transaction.atomic
def request_disposal(document, actor, *, reason, supporting_info="", request=None):
    if not (reason or "").strip():
        raise ValidationError({"reason": "A reason is required."})
    if document.legal_hold:
        raise ValidationError("This document is under legal hold and cannot be disposed of.")
    if not is_eligible(document):
        raise ValidationError("This document is not eligible for disposal yet.")
    if document.disposal_requests.filter(status=DisposalRequest.Status.PENDING).exists():
        raise ValidationError("A disposal request is already pending for this document.")
    disposal = DisposalRequest.objects.create(
        document=document,
        requested_by=actor,
        reason=reason,
        supporting_info=supporting_info,
    )
    document.status = Document.Status.DISPOSAL_REQUESTED
    document.save(update_fields=["status", "updated_at"])
    log_action(
        action="disposal.requested",
        actor=actor,
        entity=disposal,
        document=document,
        details={"reason": reason, "disposal_request": disposal.id},
        request=request,
    )
    notify(
        users_with_permission("disposal.approve"),
        type_code=NotificationType.DISPOSAL_DECISION,
        title=f"Disposal decision required - {document.reference_number}",
        message=(
            f"Document: {document.title}\n"
            f"Reference: {document.reference_number} | Department: {document.department.name}\n"
            f"Suggested retention: {document.suggested_retention_display or 'Not specified'}\n"
            "A disposal request is awaiting your decision."
        ),
        document=document,
        dedupe_key=f"disposal_decision:{disposal.id}",
    )
    return disposal


@transaction.atomic
def decide_disposal(disposal, actor, *, approve, reason, request=None):
    disposal = (
        DisposalRequest.objects.select_for_update()
        .select_related("document", "document__department", "requested_by")
        .get(pk=disposal.pk)
    )
    if disposal.status != DisposalRequest.Status.PENDING:
        raise ValidationError("This disposal request has already been decided.")
    if not (reason or "").strip():
        raise ValidationError({"reason": "A decision reason is required."})
    disposal.status = (
        DisposalRequest.Status.APPROVED if approve else DisposalRequest.Status.REJECTED
    )
    disposal.decided_by = actor
    disposal.decision_reason = reason
    disposal.decided_at = timezone.now()
    disposal.ip_address = client_ip(request)
    disposal.save()
    document = disposal.document
    if approve:
        document.status = Document.Status.DISPOSAL_APPROVED
        document.retention_status = Document.RetentionStatus.DISPOSAL_APPROVED
    else:
        document.status = Document.Status.APPROVED
    document.save(update_fields=["status", "retention_status", "updated_at"])
    log_action(
        action="disposal.approved" if approve else "disposal.rejected",
        actor=actor,
        entity=disposal,
        document=document,
        details={"reason": reason, "disposal_request": disposal.id},
        request=request,
    )
    recipients = [disposal.requested_by] + admins() + users_with_permission("audit.view")
    notify(
        recipients,
        type_code=NotificationType.DISPOSAL_RESULT,
        title=(
            f"Disposal {'approved' if approve else 'rejected'} - {document.reference_number}"
        ),
        message=reason,
        document=document,
        dedupe_key=f"disposal_result:{disposal.id}",
    )
    return disposal


@transaction.atomic
def record_destruction(
    disposal,
    actor,
    *,
    destruction_date,
    responsible_person,
    authorization_reference,
    evidence=None,
    notes="",
    request=None,
):
    disposal = (
        DisposalRequest.objects.select_for_update()
        .select_related("document", "requested_by")
        .get(pk=disposal.pk)
    )
    if disposal.status != DisposalRequest.Status.APPROVED:
        raise ValidationError("Disposal must be approved before destruction can be recorded.")
    if DestructionRecord.objects.filter(disposal_request=disposal).exists():
        raise ValidationError("A destruction record already exists for this disposal.")
    document = disposal.document
    if document.legal_hold:
        raise ValidationError("This document is under legal hold and cannot be destroyed.")
    record = DestructionRecord.objects.create(
        disposal_request=disposal,
        document=document,
        destruction_date=destruction_date,
        responsible_person=responsible_person,
        authorization_reference=authorization_reference,
        evidence=evidence or "",
        notes=notes,
        created_by=actor,
    )
    document.status = Document.Status.CLOSED
    document.retention_status = Document.RetentionStatus.CLOSED
    document.save(update_fields=["status", "retention_status", "updated_at"])
    log_action(
        action="destruction.recorded",
        actor=actor,
        entity=record,
        document=document,
        details={
            "destruction_date": str(destruction_date),
            "authorization_reference": authorization_reference,
            "responsible_person": responsible_person,
        },
        request=request,
    )
    recipients = [document.submitter] + admins() + users_with_permission("audit.view")
    notify(
        recipients,
        type_code=NotificationType.DESTRUCTION_COMPLETED,
        title=f"Destruction completed - {document.reference_number}",
        message=(
            f"Document: {document.title}\n"
            f"Destruction date: {destruction_date}\n"
            f"Authorization reference: {authorization_reference}"
        ),
        document=document,
        dedupe_key=f"destruction:{record.id}",
    )
    return record
