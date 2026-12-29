from datetime import timedelta

import pytest
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.disposal.models import DestructionRecord
from apps.documents.models import Document
from apps.notifications.models import Notification
from apps.retention.models import RetentionEvent
from apps.retention.tasks import flag_retention_eligibility

pytestmark = pytest.mark.django_db


def create_approved_document(users, document_data, *, legal_hold=False):
    today = timezone.localdate()
    return Document.objects.create(
        title="Retention test",
        submitter=users["employee"],
        department_id=document_data["department"],
        main_type_id=document_data["main_type"],
        subtype_id=document_data["subtype"],
        classification_id=document_data["classification"],
        status=Document.Status.APPROVED,
        actual_retention_years=7,
        retention_basis_type=Document.BasisType.BUSINESS,
        retention_basis_justification="Policy",
        retention_start_date=today - timedelta(days=365 * 8),
        retention_review_date=today - timedelta(days=1),
        retention_status=Document.RetentionStatus.ACTIVE,
        legal_hold=legal_hold,
    )


def test_eligibility_flagging_is_not_automatic_disposal(users, document_data):
    document = create_approved_document(users, document_data)
    result = flag_retention_eligibility()
    assert result == 1
    document.refresh_from_db()
    assert document.retention_status == Document.RetentionStatus.ELIGIBLE
    assert document.status == Document.Status.APPROVED
    assert RetentionEvent.objects.filter(
        document=document, event_type=RetentionEvent.EventType.ELIGIBLE
    ).exists()
    assert Notification.objects.filter(
        recipient=users["employee"], type_code="retention_review"
    ).exists()
    assert flag_retention_eligibility() == 0


def test_disposal_requires_authority_and_destruction_is_immutable(client, users, document_data):
    document = create_approved_document(users, document_data)
    flag_retention_eligibility()

    client.force_authenticate(users["employee"])
    denied = client.post(
        f"/api/documents/{document.id}/request-disposal/",
        {"reason": "Expired"},
        format="json",
    )
    assert denied.status_code == 403

    client.force_authenticate(users["dept_head"])
    requested = client.post(
        f"/api/documents/{document.id}/request-disposal/",
        {"reason": "Retention period has elapsed."},
        format="json",
    )
    assert requested.status_code == 201, requested.content
    disposal_id = requested.json()["id"]

    client.force_authenticate(users["employee"])
    denied_decision = client.post(
        f"/api/disposal-requests/{disposal_id}/decide/",
        {"approve": True, "reason": "ok"},
        format="json",
    )
    assert denied_decision.status_code == 403

    client.force_authenticate(users["disposal"])
    approved = client.post(
        f"/api/disposal-requests/{disposal_id}/decide/",
        {"approve": True, "reason": "Authorised after review."},
        format="json",
    )
    assert approved.status_code == 200, approved.content
    assert approved.json()["status"] == "approved"

    missing_reason = client.post(
        "/api/destruction-records/",
        {
            "disposal_request": disposal_id,
            "destruction_date": str(timezone.localdate()),
            "responsible_person": "Records Officer",
            "authorization_reference": "DA-2026-001",
        },
        format="json",
    )
    assert missing_reason.status_code == 201, missing_reason.content
    destruction = DestructionRecord.objects.get(disposal_request_id=disposal_id)
    document.refresh_from_db()
    assert document.status == Document.Status.CLOSED
    assert document.retention_status == Document.RetentionStatus.CLOSED

    destruction.responsible_person = "Someone else"
    with pytest.raises(ValidationError):
        destruction.save()
    with pytest.raises(ValidationError):
        destruction.delete()


def test_legal_hold_blocks_disposal(client, users, document_data):
    document = create_approved_document(users, document_data, legal_hold=True)
    flag_retention_eligibility()
    client.force_authenticate(users["dept_head"])
    response = client.post(
        f"/api/documents/{document.id}/request-disposal/",
        {"reason": "Expired"},
        format="json",
    )
    assert response.status_code == 400
    document.refresh_from_db()
    assert document.status == Document.Status.APPROVED


def test_retention_extension_and_legal_hold_actions(client, users, document_data):
    document = create_approved_document(users, document_data)
    client.force_authenticate(users["dept_head"])
    extended = client.post(
        f"/api/documents/{document.id}/extend-retention/",
        {"additional_years": 3, "reason": "Ongoing audit"},
        format="json",
    )
    assert extended.status_code == 200, extended.content
    assert extended.json()["retention_status"] == "extended"
    assert extended.json()["actual_retention_years"] == 10

    hold = client.post(
        f"/api/documents/{document.id}/legal-hold/",
        {"held": True, "reason": "Litigation"},
        format="json",
    )
    assert hold.status_code == 200
    assert hold.json()["legal_hold"] is True

    release = client.post(
        f"/api/documents/{document.id}/legal-hold/",
        {"held": False, "reason": "Matter closed"},
        format="json",
    )
    assert release.status_code == 200
    assert release.json()["legal_hold"] is False
