from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from apps.accounts.models import User
from apps.approvals.models import Approval
from apps.notifications.models import NotificationSetting, NotificationType
from apps.notifications.services import admins, notify, users_with_permission


@shared_task
def escalate_overdue_approvals():
    config = NotificationSetting.load()
    cutoff = timezone.now() - timedelta(days=config.overdue_days)
    approvals = Approval.objects.filter(
        decision=Approval.Decision.PENDING, created_at__lt=cutoff
    ).select_related("document", "step", "assignee_role")
    sent = 0
    for approval in approvals:
        users = list(User.objects.filter(is_active=True, role=approval.assignee_role))
        if approval.step and approval.step.scope_to_department:
            users = [user for user in users if user.department_id == approval.document.department_id]
        users.extend(admins())
        users.extend(users_with_permission("audit.view"))
        notify(
            users,
            type_code=NotificationType.WORKFLOW_OVERDUE,
            title=f"Approval overdue - {approval.document.reference_number}",
            message=(
                f"Document: {approval.document.title}\n"
                f"Stage: {approval.step.name if approval.step else 'Review'}\n"
                "This approval is past its due threshold."
            ),
            document=approval.document,
            workflow_step=approval.step,
            dedupe_key=f"overdue:{approval.id}",
        )
        sent += 1
    return sent
