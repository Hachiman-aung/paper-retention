from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.notifications.models import (
    MUTABLE_REMINDER_TYPES,
    Notification,
    NotificationSetting,
    NotificationType,
)
from apps.notifications.tasks import send_notification_email


def active_users():
    return User.objects.filter(is_active=True).select_related("role", "department")


def users_with_permission(permission_key, department=None):
    queryset = active_users()
    if department is not None:
        queryset = queryset.filter(department=department)
    return [user for user in queryset if user.has_permission_key(permission_key)]


def users_with_permission_in_scope(permission_key, document):
    result = []
    for user in active_users():
        if not user.has_permission_key(permission_key):
            continue
        if user.is_superuser or user.department_id in (None, document.department_id):
            result.append(user)
    return result


def users_with_role(role, department=None):
    queryset = active_users().filter(role=role)
    if department is not None:
        queryset = queryset.filter(department=department)
    return list(queryset)


def admins():
    return users_with_permission("system.configure")


def retention_recipients(document):
    users = [document.submitter]
    users.extend(users_with_permission_in_scope("retention.configure", document))
    users.extend(admins())
    return users


def notify(
    users,
    *,
    type_code,
    title,
    message="",
    document=None,
    workflow_step=None,
    dedupe_key="",
    send_email=True,
):
    config = NotificationSetting.load()
    recipients = {user.id: user for user in users if user is not None and user.is_active}
    created = []
    for user in recipients.values():
        if user.mute_noncritical_reminders and type_code in MUTABLE_REMINDER_TYPES:
            continue
        if dedupe_key and Notification.objects.filter(recipient=user, dedupe_key=dedupe_key).exists():
            continue
        email_enabled = send_email and config.email_enabled
        notification = Notification.objects.create(
            recipient=user,
            type_code=type_code,
            title=title,
            message=message,
            document=document,
            workflow_step=workflow_step,
            dedupe_key=dedupe_key,
            in_app_visible=config.in_app_enabled,
            email_status=(
                Notification.EmailStatus.PENDING
                if email_enabled
                else Notification.EmailStatus.SKIPPED
            ),
        )
        created.append(notification)
        if email_enabled:
            notification_id = notification.id
            transaction.on_commit(lambda nid=notification_id: send_notification_email.delay(nid))
    return created


def notify_step_pending(document, step, instance, type_code=NotificationType.WORKFLOW_ACTION):
    recipients = users_with_role(step.role, document.department if step.scope_to_department else None)
    reference = document.reference_number
    title = f"{step.name} required - {reference}"
    message = (
        f"Document: {document.title}\n"
        f"Reference: {reference} | Department: {document.department.name}\n"
        f"Suggested retention: {document.suggested_retention_display or 'Not specified'} | "
        f"Current stage: {step.name}"
    )
    return notify(
        recipients,
        type_code=type_code,
        title=title,
        message=message,
        document=document,
        workflow_step=step,
        dedupe_key=f"workflow:{instance.id}:{step.id}",
    )


def notify_returned(document, comment=""):
    title = f"Document returned for correction - {document.reference_number}"
    message = comment or "Your document was returned for correction."
    return notify(
        [document.submitter],
        type_code=NotificationType.RETURNED,
        title=title,
        message=message,
        document=document,
        dedupe_key=f"returned:{document.id}:{timezone.now().timestamp()}",
    )


def notify_approved(document):
    title = f"Document approved - {document.reference_number}"
    return notify(
        [document.submitter],
        type_code=NotificationType.WORKFLOW_ACTION,
        title=title,
        message="All approval stages are complete. Retention monitoring is now active.",
        document=document,
    )


def notify_rejected(document, comment=""):
    title = f"Document rejected - {document.reference_number}"
    return notify(
        [document.submitter],
        type_code=NotificationType.RETURNED,
        title=title,
        message=comment or "Your document was rejected.",
        document=document,
        dedupe_key=f"rejected:{document.id}:{timezone.now().timestamp()}",
    )
