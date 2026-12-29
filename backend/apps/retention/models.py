from django.conf import settings
from django.db import models


class RetentionEvent(models.Model):
    class EventType(models.TextChoices):
        CONFIRMED = "confirmed", "Retention confirmed"
        CHANGED = "changed", "Retention changed"
        EXTENDED = "extended", "Retention extended"
        ENDED = "ended", "Retention ended"
        LEGAL_HOLD = "legal_hold", "Legal hold applied"
        LEGAL_HOLD_RELEASED = "legal_hold_released", "Legal hold released"
        ELIGIBLE = "eligible", "Flagged eligible for review"

    document = models.ForeignKey("documents.Document", on_delete=models.CASCADE, related_name="retention_events")
    event_type = models.CharField(max_length=30, choices=EventType.choices)
    reason = models.TextField(blank=True)
    previous_values = models.JSONField(default=dict, blank=True)
    new_values = models.JSONField(default=dict, blank=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="retention_events"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.document.reference_number} {self.event_type}"
