from dateutil.relativedelta import relativedelta
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.audit_logs.services import log_action
from apps.documents.models import Document
from apps.retention.models import RetentionEvent


def snapshot(document):
    return {
        "actual_retention_years": document.actual_retention_years,
        "retention_basis_type": document.retention_basis_type,
        "retention_basis_justification": document.retention_basis_justification,
        "retention_start_date": str(document.retention_start_date or ""),
        "retention_review_date": str(document.retention_review_date or ""),
        "retention_status": document.retention_status,
        "legal_hold": document.legal_hold,
    }


@transaction.atomic
def confirm_retention(
    document,
    actor,
    *,
    years,
    basis_type,
    justification,
    start_date=None,
    reason="",
    request=None,
    event_type=RetentionEvent.EventType.CONFIRMED,
):
    if years in (None, "") or int(years) <= 0:
        raise ValidationError({"actual_retention_years": "Enter a positive retention period in years."})
    years = int(years)
    if basis_type not in Document.BasisType.values:
        raise ValidationError({"retention_basis_type": "Select a valid retention basis."})
    if not (justification or "").strip():
        raise ValidationError({"retention_basis_justification": "A justification is required."})
    if document.status == Document.Status.CLOSED:
        raise ValidationError("Closed records cannot be changed.")
    start = start_date or document.retention_start_date or document.record_end_date
    start = start or document.calendar_date or document.record_start_date or timezone.localdate()
    review_date = start + relativedelta(years=years)
    previous = snapshot(document)
    document.actual_retention_years = years
    document.retention_basis_type = basis_type
    document.retention_basis_justification = justification
    document.retention_start_date = start
    document.retention_review_date = review_date
    document.retention_status = (
        Document.RetentionStatus.ACTIVE
        if event_type == RetentionEvent.EventType.CONFIRMED
        else Document.RetentionStatus.EXTENDED
    )
    document.retention_confirmed_by = actor
    document.retention_confirmed_at = timezone.now()
    document.save(
        update_fields=[
            "actual_retention_years",
            "retention_basis_type",
            "retention_basis_justification",
            "retention_start_date",
            "retention_review_date",
            "retention_status",
            "retention_confirmed_by",
            "retention_confirmed_at",
            "updated_at",
        ]
    )
    event = RetentionEvent.objects.create(
        document=document,
        event_type=event_type,
        reason=reason,
        previous_values=previous,
        new_values=snapshot(document),
        actor=actor,
    )
    log_action(
        action="retention.confirmed" if event_type == RetentionEvent.EventType.CONFIRMED else "retention.changed",
        actor=actor,
        entity=document,
        document=document,
        details={"event_id": event.id, "new": event.new_values, "previous": previous},
        request=request,
    )
    return event


@transaction.atomic
def extend_retention(document, actor, *, additional_years, reason, request=None):
    if document.status == Document.Status.CLOSED:
        raise ValidationError("Closed records cannot be changed.")
    if not document.actual_retention_years or not document.retention_review_date:
        raise ValidationError("Confirm the retention period before extending it.")
    if additional_years in (None, "") or int(additional_years) <= 0:
        raise ValidationError({"additional_years": "Enter a positive number of years."})
    if not (reason or "").strip():
        raise ValidationError({"reason": "A reason is required."})
    additional_years = int(additional_years)
    previous = snapshot(document)
    document.actual_retention_years += additional_years
    document.retention_review_date = document.retention_review_date + relativedelta(years=additional_years)
    document.retention_status = Document.RetentionStatus.EXTENDED
    document.save(
        update_fields=["actual_retention_years", "retention_review_date", "retention_status", "updated_at"]
    )
    event = RetentionEvent.objects.create(
        document=document,
        event_type=RetentionEvent.EventType.EXTENDED,
        reason=reason,
        previous_values=previous,
        new_values=snapshot(document),
        actor=actor,
    )
    log_action(
        action="retention.extended",
        actor=actor,
        entity=document,
        document=document,
        details={"event_id": event.id, "additional_years": additional_years, "reason": reason},
        request=request,
    )
    return event


@transaction.atomic
def set_legal_hold(document, actor, *, held, reason, request=None):
    if document.status == Document.Status.CLOSED:
        raise ValidationError("Closed records cannot be changed.")
    if held and not (reason or "").strip():
        raise ValidationError({"reason": "A reason is required to apply a legal hold."})
    previous = snapshot(document)
    document.legal_hold = held
    document.legal_hold_reason = reason if held else ""
    document.save(update_fields=["legal_hold", "legal_hold_reason", "updated_at"])
    event = RetentionEvent.objects.create(
        document=document,
        event_type=(
            RetentionEvent.EventType.LEGAL_HOLD if held else RetentionEvent.EventType.LEGAL_HOLD_RELEASED
        ),
        reason=reason,
        previous_values=previous,
        new_values=snapshot(document),
        actor=actor,
    )
    log_action(
        action="retention.legal_hold" if held else "retention.legal_hold_released",
        actor=actor,
        entity=document,
        document=document,
        details={"event_id": event.id, "reason": reason},
        request=request,
    )
    return event


@transaction.atomic
def end_retention(document, actor, *, reason, request=None):
    if document.status == Document.Status.CLOSED:
        raise ValidationError("Closed records cannot be changed.")
    if not (reason or "").strip():
        raise ValidationError({"reason": "A reason is required."})
    previous = snapshot(document)
    document.retention_status = Document.RetentionStatus.CLOSED
    document.save(update_fields=["retention_status", "updated_at"])
    event = RetentionEvent.objects.create(
        document=document,
        event_type=RetentionEvent.EventType.ENDED,
        reason=reason,
        previous_values=previous,
        new_values=snapshot(document),
        actor=actor,
    )
    log_action(
        action="retention.ended",
        actor=actor,
        entity=document,
        document=document,
        details={"event_id": event.id, "reason": reason},
        request=request,
    )
    return event
