import os

from django.conf import settings
from django.db import models
from django.utils import timezone


class DocumentType(models.Model):
    name = models.CharField(max_length=150, unique=True)
    code = models.SlugField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    allows_free_text = models.BooleanField(
        default=False,
        help_text="Allow a free-text description or custom subtype when this type is selected.",
    )
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class DocumentSubtype(models.Model):
    main_type = models.ForeignKey(DocumentType, on_delete=models.PROTECT, related_name="subtypes")
    name = models.CharField(max_length=200)
    code = models.SlugField(max_length=120, unique=True)
    description = models.TextField(blank=True)
    suggested_retention_base = models.CharField(
        max_length=150,
        blank=True,
        help_text="Example: contract period. Leave blank when the period is counted from the record start date.",
    )
    suggested_retention_years = models.PositiveSmallIntegerField(null=True, blank=True)
    suggested_retention_note = models.TextField(blank=True)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["main_type__name", "name"]
        unique_together = [("main_type", "name")]

    def __str__(self):
        return f"{self.main_type.name} - {self.name}"

    @property
    def suggested_retention_display(self):
        if self.suggested_retention_years and self.suggested_retention_base:
            return f"{self.suggested_retention_base} + {self.suggested_retention_years} years"
        if self.suggested_retention_years:
            return f"{self.suggested_retention_years} years"
        if self.suggested_retention_base:
            return self.suggested_retention_base
        return self.suggested_retention_note


class Classification(models.Model):
    class Sensitivity(models.TextChoices):
        CRITICAL = "critical", "Critical"
        HIGH = "high", "High"
        MEDIUM = "medium", "Medium"
        LOW = "low", "Low"

    name = models.CharField(max_length=150, unique=True)
    code = models.SlugField(max_length=100, unique=True)
    sensitivity = models.CharField(max_length=20, choices=Sensitivity.choices, default=Sensitivity.MEDIUM)
    visibility = models.CharField(max_length=255, blank=True)
    requires_authorized_users = models.BooleanField(default=False)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Document(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PENDING_APPROVAL = "pending_approval", "Pending approval"
        RETURNED = "returned", "Returned for correction"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        DISPOSAL_REQUESTED = "disposal_requested", "Disposal requested"
        DISPOSAL_APPROVED = "disposal_approved", "Disposal approved"
        CLOSED = "closed", "Closed"

    class RetentionStatus(models.TextChoices):
        NOT_SET = "", "Not set"
        ACTIVE = "active", "Active"
        EXTENDED = "extended", "Extended"
        ELIGIBLE = "eligible_for_review", "Eligible for review"
        DISPOSAL_APPROVED = "disposal_approved", "Disposal approved"
        CLOSED = "closed", "Closed"

    class BasisType(models.TextChoices):
        BUSINESS = "business", "Business"
        LEGAL = "legal", "Legal"
        CONTRACTUAL = "contractual", "Contractual"
        REGULATORY = "regulatory", "Regulatory"
        OTHER = "other", "Other"

    reference_number = models.CharField(max_length=40, unique=True, blank=True)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    other_description = models.TextField(blank=True)
    submitter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="documents")
    department = models.ForeignKey("departments.Department", on_delete=models.PROTECT, related_name="documents")
    main_type = models.ForeignKey(DocumentType, on_delete=models.PROTECT, related_name="documents")
    subtype = models.ForeignKey(
        DocumentSubtype, null=True, blank=True, on_delete=models.PROTECT, related_name="documents"
    )
    classification = models.ForeignKey(Classification, on_delete=models.PROTECT, related_name="documents")
    record_start_date = models.DateField(null=True, blank=True)
    record_end_date = models.DateField(null=True, blank=True)
    calendar_date = models.DateField(null=True, blank=True)
    authorized_users = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name="authorized_documents"
    )
    authorized_groups = models.CharField(max_length=500, blank=True)
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.DRAFT)
    suggested_retention_base = models.CharField(max_length=150, blank=True)
    suggested_retention_years = models.PositiveSmallIntegerField(null=True, blank=True)
    suggested_retention_text = models.TextField(blank=True)
    actual_retention_years = models.PositiveSmallIntegerField(null=True, blank=True)
    retention_basis_type = models.CharField(max_length=20, choices=BasisType.choices, blank=True)
    retention_basis_justification = models.TextField(blank=True)
    retention_start_date = models.DateField(null=True, blank=True)
    retention_review_date = models.DateField(null=True, blank=True)
    retention_status = models.CharField(
        max_length=30, choices=RetentionStatus.choices, default=RetentionStatus.NOT_SET, blank=True
    )
    legal_hold = models.BooleanField(default=False)
    legal_hold_reason = models.TextField(blank=True)
    retention_confirmed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="confirmed_retention_documents",
    )
    retention_confirmed_at = models.DateTimeField(null=True, blank=True)
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.reference_number} - {self.title}"

    @property
    def suggested_retention_display(self):
        if self.subtype_id:
            return self.subtype.suggested_retention_display or self.suggested_retention_text
        if self.suggested_retention_years and self.suggested_retention_base:
            return f"{self.suggested_retention_base} + {self.suggested_retention_years} years"
        if self.suggested_retention_years:
            return f"{self.suggested_retention_years} years"
        return self.suggested_retention_text

    def apply_suggested_retention(self):
        if self.subtype_id:
            self.suggested_retention_base = self.subtype.suggested_retention_base
            self.suggested_retention_years = self.subtype.suggested_retention_years
            self.suggested_retention_text = self.subtype.suggested_retention_note

    def save(self, *args, **kwargs):
        if not self.reference_number:
            year = timezone.now().year
            prefix = f"DOC-{year}-"
            sequence = Document.objects.filter(reference_number__startswith=prefix).count() + 1
            reference = f"{prefix}{sequence:04d}"
            while Document.objects.filter(reference_number=reference).exists():
                sequence += 1
                reference = f"{prefix}{sequence:04d}"
            self.reference_number = reference
        super().save(*args, **kwargs)


def document_file_path(instance, filename):
    name = os.path.basename(filename)
    return f"documents/{instance.document_id}/{name}"


class DocumentFile(models.Model):
    class ScanStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        CLEAN = "clean", "Clean"
        INFECTED = "infected", "Infected"
        SKIPPED = "skipped", "Skipped"

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="files")
    file = models.FileField(upload_to=document_file_path)
    original_name = models.CharField(max_length=255)
    mime_type = models.CharField(max_length=150, blank=True)
    size = models.PositiveBigIntegerField(default=0)
    checksum_sha256 = models.CharField(max_length=64, blank=True)
    version = models.PositiveIntegerField(default=1)
    scan_status = models.CharField(max_length=20, choices=ScanStatus.choices, default=ScanStatus.PENDING)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="uploaded_files"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.original_name
