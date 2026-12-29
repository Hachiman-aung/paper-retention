from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.approvals.models import Approval
from apps.audit_logs.services import client_ip, log_action
from apps.documents.models import Document
from apps.notifications.services import notify_approved, notify_rejected, notify_returned, notify_step_pending
from apps.retention.services import confirm_retention
from apps.workflows.models import WorkflowInstance


def can_decide(user, approval):
    if not user.has_permission_key("document.approve"):
        return False
    if user.is_superuser:
        return True
    if not approval.assignee_role_id or user.role_id != approval.assignee_role_id:
        return False
    step = approval.step
    if step and step.scope_to_department and user.department_id != approval.document.department_id:
        return False
    return True


@transaction.atomic
def decide_approval(approval, *, actor, decision, comment="", retention_data=None, request=None):
    approval = (
        Approval.objects.select_for_update()
        .select_related("document", "document__department", "workflow_instance", "step")
        .get(pk=approval.pk)
    )
    if approval.decision != Approval.Decision.PENDING:
        raise ValidationError("This approval has already been decided.")
    if not can_decide(actor, approval):
        raise PermissionDenied("You are not the assigned reviewer for this step.")
    if decision not in {
        Approval.Decision.APPROVED,
        Approval.Decision.REJECTED,
        Approval.Decision.RETURNED,
    }:
        raise ValidationError({"decision": "Choose approve, reject or return."})
    if decision != Approval.Decision.APPROVED and not (comment or "").strip():
        raise ValidationError({"comment": "A reason is required when rejecting or returning."})
    if decision == Approval.Decision.APPROVED and not actor.has_permission_key("document.approve"):
        raise PermissionDenied("You do not have approval permission.")
    if decision != Approval.Decision.APPROVED and not actor.has_permission_key("document.reject"):
        raise PermissionDenied("You do not have rejection permission.")

    document = approval.document
    instance = approval.workflow_instance
    approval.decision = decision
    approval.comment = comment
    approval.decided_by = actor
    approval.decided_at = timezone.now()
    approval.ip_address = client_ip(request)
    approval.user_agent = (request.META.get("HTTP_USER_AGENT", "")[:500] if request else "")
    approval.save()

    if decision == Approval.Decision.RETURNED:
        instance.status = WorkflowInstance.Status.RETURNED
        instance.current_step = None
        instance.save(update_fields=["status", "current_step"])
        document.status = Document.Status.RETURNED
        document.save(update_fields=["status", "updated_at"])
        log_action(
            action="approval.returned",
            actor=actor,
            entity=approval,
            document=document,
            details={"step": approval.step.name if approval.step else "", "comment": comment},
            request=request,
        )
        notify_returned(document, comment)
        return approval

    if decision == Approval.Decision.REJECTED:
        instance.status = WorkflowInstance.Status.CANCELLED
        instance.current_step = None
        instance.save(update_fields=["status", "current_step"])
        document.status = Document.Status.REJECTED
        document.save(update_fields=["status", "updated_at"])
        log_action(
            action="approval.rejected",
            actor=actor,
            entity=approval,
            document=document,
            details={"step": approval.step.name if approval.step else "", "comment": comment},
            request=request,
        )
        notify_rejected(document, comment)
        return approval

    next_step = (
        instance.template.steps.filter(active=True, order__gt=approval.order).order_by("order").first()
    )
    if next_step is not None:
        instance.current_step = next_step
        instance.save(update_fields=["current_step"])
        Approval.objects.create(
            workflow_instance=instance,
            document=document,
            step=next_step,
            order=next_step.order,
            assignee_role=next_step.role,
        )
        log_action(
            action="approval.approved",
            actor=actor,
            entity=approval,
            document=document,
            details={"step": approval.step.name if approval.step else "", "next_step": next_step.name},
            request=request,
        )
        notify_step_pending(document, next_step, instance)
        return approval

    if document.actual_retention_years is None or retention_data:
        if not retention_data:
            raise ValidationError(
                {
                    "retention": (
                        "Confirm the actual retention period and basis before completing final approval."
                    )
                }
            )
        confirm_retention(
            document,
            actor,
            years=retention_data.get("actual_retention_years"),
            basis_type=retention_data.get("retention_basis_type"),
            justification=retention_data.get("retention_basis_justification"),
            start_date=retention_data.get("retention_start_date"),
            reason="Confirmed during final approval.",
            request=request,
        )
    instance.status = WorkflowInstance.Status.COMPLETED
    instance.current_step = None
    instance.completed_at = timezone.now()
    instance.save(update_fields=["status", "current_step", "completed_at"])
    document.status = Document.Status.APPROVED
    document.save(update_fields=["status", "updated_at"])
    log_action(
        action="document.approved",
        actor=actor,
        entity=document,
        document=document,
        details={"workflow_instance": instance.id},
        request=request,
    )
    notify_approved(document)
    return approval
