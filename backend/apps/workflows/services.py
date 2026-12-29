from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.approvals.models import Approval
from apps.audit_logs.services import log_action
from apps.documents.models import Document
from apps.notifications.models import NotificationType
from apps.notifications.services import notify_step_pending
from apps.workflows.models import WorkflowInstance, WorkflowTemplate


def select_template(document):
    template = WorkflowTemplate.objects.filter(active=True, main_type=document.main_type).first()
    if template is None:
        template = WorkflowTemplate.objects.filter(active=True, is_default=True).first()
    if template is None:
        template = (
            WorkflowTemplate.objects.filter(active=True, main_type__isnull=True).order_by("id").first()
        )
    if template is None:
        raise ValidationError("No active workflow template is configured.")
    return template


@transaction.atomic
def start_workflow(document, actor=None, request=None):
    if document.workflow_instances.filter(status=WorkflowInstance.Status.RUNNING).exists():
        raise ValidationError("This document already has a running workflow.")
    template = select_template(document)
    steps = list(template.steps.filter(active=True).order_by("order"))
    if not steps:
        raise ValidationError("The selected workflow template has no active steps.")
    was_returned = document.status == Document.Status.RETURNED
    instance = WorkflowInstance.objects.create(
        document=document, template=template, current_step=steps[0]
    )
    Approval.objects.create(
        workflow_instance=instance,
        document=document,
        step=steps[0],
        order=steps[0].order,
        assignee_role=steps[0].role,
    )
    document.status = Document.Status.PENDING_APPROVAL
    document.save(update_fields=["status", "updated_at"])
    log_action(
        action="document.resubmitted" if was_returned else "document.submitted",
        actor=actor,
        entity=document,
        document=document,
        details={"workflow_instance": instance.id, "first_step": steps[0].name},
        request=request,
    )
    notify_step_pending(
        document,
        steps[0],
        instance,
        NotificationType.RESUBMITTED if was_returned else NotificationType.WORKFLOW_ACTION,
    )
    return instance
