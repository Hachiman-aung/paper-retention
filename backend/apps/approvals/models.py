from django.conf import settings
from django.db import models


class Approval(models.Model):
    class Decision(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        RETURNED = "returned", "Returned for correction"

    workflow_instance = models.ForeignKey(
        "workflows.WorkflowInstance", on_delete=models.CASCADE, related_name="approvals"
    )
    document = models.ForeignKey("documents.Document", on_delete=models.CASCADE, related_name="approvals")
    step = models.ForeignKey(
        "workflows.WorkflowStep", null=True, blank=True, on_delete=models.SET_NULL, related_name="approvals"
    )
    order = models.PositiveSmallIntegerField(default=1)
    assignee_role = models.ForeignKey(
        "accounts.Role", null=True, blank=True, on_delete=models.SET_NULL, related_name="approvals"
    )
    decision = models.CharField(max_length=20, choices=Decision.choices, default=Decision.PENDING)
    comment = models.TextField(blank=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="approval_decisions",
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.document.reference_number} step {self.order} ({self.decision})"
