from django.db import models


class WorkflowTemplate(models.Model):
    name = models.CharField(max_length=150, unique=True)
    description = models.TextField(blank=True)
    main_type = models.ForeignKey(
        "documents.DocumentType",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="workflow_templates",
    )
    is_default = models.BooleanField(default=False)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_default", "name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if self.is_default and self.active:
            WorkflowTemplate.objects.filter(is_default=True).exclude(pk=self.pk).update(is_default=False)
        super().save(*args, **kwargs)


class WorkflowStep(models.Model):
    template = models.ForeignKey(WorkflowTemplate, on_delete=models.CASCADE, related_name="steps")
    order = models.PositiveSmallIntegerField()
    name = models.CharField(max_length=150)
    role = models.ForeignKey("accounts.Role", on_delete=models.PROTECT, related_name="workflow_steps")
    scope_to_department = models.BooleanField(
        default=False,
        help_text="Only users from the document's department can act on this step.",
    )
    permission_key = models.CharField(max_length=100, default="document.approve")
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["template", "order"]
        unique_together = [("template", "order")]

    def __str__(self):
        return f"{self.template.name} - {self.order}. {self.name}"


class WorkflowInstance(models.Model):
    class Status(models.TextChoices):
        RUNNING = "running", "Running"
        COMPLETED = "completed", "Completed"
        RETURNED = "returned", "Returned"
        CANCELLED = "cancelled", "Cancelled"

    document = models.ForeignKey(
        "documents.Document", on_delete=models.CASCADE, related_name="workflow_instances"
    )
    template = models.ForeignKey(WorkflowTemplate, on_delete=models.PROTECT, related_name="instances")
    current_step = models.ForeignKey(
        WorkflowStep, null=True, blank=True, on_delete=models.SET_NULL, related_name="current_instances"
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.RUNNING)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self):
        return f"{self.document.reference_number} workflow"

    @property
    def next_step(self):
        if not self.current_step_id:
            return None
        return (
            self.template.steps.filter(active=True, order__gt=self.current_step.order).order_by("order").first()
        )
