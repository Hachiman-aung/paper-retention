from django.conf import settings
from django.db import models


class NotificationType:
    WORKFLOW_ACTION = "workflow_action"
    RETURNED = "returned"
    RESUBMITTED = "resubmitted"
    RETENTION_REVIEW = "retention_review"
    RETENTION_EXPIRY = "retention_expiry"
    DISPOSAL_DECISION = "disposal_decision"
    DISPOSAL_RESULT = "disposal_result"
    DESTRUCTION_COMPLETED = "destruction_completed"
    WORKFLOW_OVERDUE = "workflow_overdue"
    SYSTEM = "system"


MUTABLE_REMINDER_TYPES = {NotificationType.RETENTION_EXPIRY}


class Notification(models.Model):
    class EmailStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        SENT = "sent", "Sent"
        FAILED = "failed", "Failed"
        SKIPPED = "skipped", "Skipped (email not configured)"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    type_code = models.CharField(max_length=50)
    title = models.CharField(max_length=255)
    message = models.TextField(blank=True)
    document = models.ForeignKey(
        "documents.Document", null=True, blank=True, on_delete=models.CASCADE, related_name="notifications"
    )
    workflow_step = models.ForeignKey(
        "workflows.WorkflowStep",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="notifications",
    )
    is_read = models.BooleanField(default=False)
    in_app_visible = models.BooleanField(default=True)
    email_status = models.CharField(max_length=20, choices=EmailStatus.choices, default=EmailStatus.SKIPPED)
    dedupe_key = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    failure_message = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["recipient", "dedupe_key"],
                condition=models.Q(dedupe_key__gt=""),
                name="unique_notification_dedupe",
            )
        ]

    def __str__(self):
        return f"{self.recipient_id} - {self.title}"

    @property
    def link(self):
        if self.document_id:
            return f"/documents/{self.document_id}"
        return "/"


class NotificationSetting(models.Model):
    email_enabled = models.BooleanField(default=True)
    in_app_enabled = models.BooleanField(default=True)
    reminder_days_before = models.PositiveIntegerField(default=30)
    overdue_days = models.PositiveIntegerField(default=7)
    sender_email = models.EmailField(blank=True)
    digest_mode = models.BooleanField(default=False)
    role_event_matrix = models.JSONField(default=dict, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return "Notification settings"

    @classmethod
    def load(cls):
        instance, _ = cls.objects.get_or_create(pk=1)
        return instance
