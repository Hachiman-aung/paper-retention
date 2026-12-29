import logging

from celery import shared_task
from django.conf import settings
from django.utils import timezone

from apps.notifications.email import EmailNotConfigured, send_mail
from apps.notifications.models import Notification

logger = logging.getLogger(__name__)


def _build_html(notification):
    link = f"{settings.FRONTEND_URL.rstrip('/')}{notification.link}"
    body = notification.message.replace("\n", "<br>")
    return (
        f"<p>{body}</p>"
        f'<p><a href="{link}">Open in DocuFlow</a></p>'
        f"<p style=\"color:#666\">DocuFlow Records Management</p>"
    )


@shared_task(bind=True, max_retries=3)
def send_notification_email(self, notification_id):
    try:
        notification = Notification.objects.select_related("recipient", "document").get(id=notification_id)
    except Notification.DoesNotExist:
        return "missing"
    if notification.email_status == Notification.EmailStatus.SENT:
        return "already-sent"
    if not notification.recipient.email:
        notification.email_status = Notification.EmailStatus.SKIPPED
        notification.failure_message = "Recipient has no email address."
        notification.save(update_fields=["email_status", "failure_message"])
        return "no-email"
    try:
        send_mail(
            recipient=notification.recipient.email,
            subject=notification.title,
            html_body=_build_html(notification),
        )
    except EmailNotConfigured as exc:
        notification.email_status = Notification.EmailStatus.SKIPPED
        notification.failure_message = str(exc)
        notification.save(update_fields=["email_status", "failure_message"])
        return "skipped"
    except Exception as exc:
        notification.failure_message = str(exc)[:2000]
        if self.request.retries < self.max_retries:
            notification.save(update_fields=["failure_message"])
            raise self.retry(exc=exc, countdown=60 * (2**self.request.retries))
        notification.email_status = Notification.EmailStatus.FAILED
        notification.save(update_fields=["email_status", "failure_message"])
        logger.exception("Permanent email delivery failure for notification %s", notification_id)
        return "failed"
    notification.email_status = Notification.EmailStatus.SENT
    notification.sent_at = timezone.now()
    notification.failure_message = ""
    notification.save(update_fields=["email_status", "sent_at", "failure_message"])
    return "sent"
