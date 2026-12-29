import pytest

from apps.approvals.models import Approval
from apps.audit_logs.models import AuditLog
from apps.notifications.models import Notification

pytestmark = pytest.mark.django_db


def submit_document(client, users, document_data):
    client.force_authenticate(users["employee"])
    response = client.post("/api/documents/", document_data, format="json")
    assert response.status_code == 201, response.content
    document = response.json()
    submitted = client.post(f"/api/documents/{document['id']}/submit_for_review/")
    assert submitted.status_code == 200, submitted.content
    return submitted.json()


def pending_approvals(client, user):
    client.force_authenticate(user)
    response = client.get("/api/approvals/?mine=1&decision=pending")
    assert response.status_code == 200
    return response.json()["results"]


def test_full_approval_chain_requires_retention_and_audits(client, users, document_data):
    document = submit_document(client, users, document_data)
    assert document["status"] == "pending_approval"
    assert document["current_workflow"]["current_step"] == "Department Head Review"

    pending = pending_approvals(client, users["dept_head"])
    assert len(pending) == 1
    approval_id = pending[0]["id"]
    client.force_authenticate(users["dept_head_hr"])
    denied = client.post(
        f"/api/approvals/{approval_id}/decide/",
        {"decision": "approved", "comment": "wrong department"},
        format="json",
    )
    assert denied.status_code == 403
    client.force_authenticate(users["dept_head"])
    first = client.post(
        f"/api/approvals/{approval_id}/decide/",
        {"decision": "approved", "comment": "Department approved"},
        format="json",
    )
    assert first.status_code == 200, first.content
    assert first.json()["decision"] == "approved"

    audit_queue = pending_approvals(client, users["audit"])
    assert len(audit_queue) == 1
    assert audit_queue[0]["step_name"] == "Audit & Compliance Review"
    client.force_authenticate(users["audit"])
    second = client.post(
        f"/api/approvals/{audit_queue[0]['id']}/decide/",
        {"decision": "approved", "comment": "Audit approved"},
        format="json",
    )
    assert second.status_code == 200, second.content

    finance_queue = pending_approvals(client, users["finance"])
    assert len(finance_queue) == 1
    assert finance_queue[0]["suggested_retention_display"]
    client.force_authenticate(users["finance"])
    missing_retention = client.post(
        f"/api/approvals/{finance_queue[0]['id']}/decide/",
        {"decision": "approved", "comment": "Final approval"},
        format="json",
    )
    assert missing_retention.status_code == 400
    assert "retention" in missing_retention.json()

    final = client.post(
        f"/api/approvals/{finance_queue[0]['id']}/decide/",
        {
            "decision": "approved",
            "comment": "Final approval",
            "actual_retention_years": 8,
            "retention_basis_type": "business",
            "retention_basis_justification": "Business requirement confirmed.",
            "retention_start_date": "2026-01-01",
        },
        format="json",
    )
    assert final.status_code == 200, final.content

    client.force_authenticate(users["employee"])
    detail = client.get(f"/api/documents/{document['id']}/").json()
    assert detail["status"] == "approved"
    assert detail["actual_retention_years"] == 8
    assert detail["suggested_retention_years"] == 7
    assert detail["retention_basis_type"] == "business"
    assert detail["retention_review_date"] == "2034-01-01"
    assert detail["retention_status"] == "active"
    assert [a["decision"] for a in detail["approvals"]] == ["approved", "approved", "approved"]

    actions = set(AuditLog.objects.values_list("action", flat=True))
    assert {"document.registered", "document.submitted", "approval.approved", "document.approved", "retention.confirmed"} <= actions
    assert Notification.objects.filter(recipient=users["employee"], type_code="workflow_action").exists()

    unread = client.get("/api/notifications/unread-count/")
    assert unread.status_code == 200
    assert unread.json()["count"] >= 1
    marked = client.post("/api/notifications/mark-all-read/")
    assert marked.status_code == 200


def test_return_with_reason_and_resubmit(client, users, document_data):
    document = submit_document(client, users, document_data)
    approval_id = pending_approvals(client, users["dept_head"])[0]["id"]
    client.force_authenticate(users["dept_head"])
    comment = "Please add the missing fiscal year."
    returned = client.post(
        f"/api/approvals/{approval_id}/decide/",
        {"decision": "returned", "comment": comment},
        format="json",
    )
    assert returned.status_code == 200, returned.content
    client.force_authenticate(users["employee"])
    detail = client.get(f"/api/documents/{document['id']}/").json()
    assert detail["status"] == "returned"
    resubmitted = client.post(f"/api/documents/{document['id']}/submit_for_review/")
    assert resubmitted.status_code == 200, resubmitted.content
    assert resubmitted.json()["status"] == "pending_approval"
    assert Approval.objects.filter(workflow_instance__document_id=document["id"]).count() == 2
    assert Notification.objects.filter(
        recipient=users["dept_head"], type_code="resubmitted"
    ).exists()
