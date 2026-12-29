from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class DisposalRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    document = models.ForeignKey("documents.Document", on_delete=models.PROTECT, related_name="disposal_requests")
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="disposal_requests"
    )
    reason = models.TextField()
    supporting_info = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="disposal_decisions",
    )
    decision_reason = models.TextField(blank=True)
    decided_at = models.DateTimeField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.document.reference_number} disposal ({self.status})"


class DestructionRecord(models.Model):
    disposal_request = models.OneToOneField(
        DisposalRequest, on_delete=models.PROTECT, related_name="destruction_record"
    )
    document = models.ForeignKey("documents.Document", on_delete=models.PROTECT, related_name="destruction_records")
    destruction_date = models.DateField()
    responsible_person = models.CharField(max_length=255)
    authorization_reference = models.CharField(max_length=255)
    evidence = models.FileField(upload_to="destruction-evidence/%Y/%m/", blank=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="destruction_records"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Destruction {self.document.reference_number}"

    def save(self, *args, **kwargs):
        if self.pk and DestructionRecord.objects.filter(pk=self.pk).exists():
            raise ValidationError("Destruction records are immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Destruction records cannot be deleted.")
