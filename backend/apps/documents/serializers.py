from django.utils import timezone
from rest_framework import serializers

from apps.accounts.models import User
from apps.accounts.serializers import UserSummarySerializer
from apps.departments.models import Department
from apps.departments.serializers import DepartmentSummarySerializer
from apps.documents import access
from apps.documents.models import (
    Classification,
    Document,
    DocumentFile,
    DocumentSubtype,
    DocumentType,
)


class DocumentTypeSerializer(serializers.ModelSerializer):
    subtype_count = serializers.IntegerField(source="subtypes.count", read_only=True)

    class Meta:
        model = DocumentType
        fields = [
            "id",
            "name",
            "code",
            "description",
            "allows_free_text",
            "active",
            "subtype_count",
            "created_at",
            "updated_at",
        ]


class DocumentSubtypeSerializer(serializers.ModelSerializer):
    main_type_name = serializers.CharField(source="main_type.name", read_only=True)
    suggested_retention_display = serializers.CharField(read_only=True)

    class Meta:
        model = DocumentSubtype
        fields = [
            "id",
            "main_type",
            "main_type_name",
            "name",
            "code",
            "description",
            "suggested_retention_base",
            "suggested_retention_years",
            "suggested_retention_note",
            "suggested_retention_display",
            "active",
            "created_at",
            "updated_at",
        ]


class ClassificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Classification
        fields = [
            "id",
            "name",
            "code",
            "sensitivity",
            "visibility",
            "requires_authorized_users",
            "active",
            "created_at",
            "updated_at",
        ]


class DocumentFileSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(source="uploaded_by.display_name", read_only=True)
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = DocumentFile
        fields = [
            "id",
            "original_name",
            "mime_type",
            "size",
            "checksum_sha256",
            "version",
            "scan_status",
            "uploaded_by_name",
            "created_at",
            "download_url",
        ]

    def get_download_url(self, obj):
        return f"/api/documents/{obj.document_id}/download/?file={obj.id}"


class DocumentListSerializer(serializers.ModelSerializer):
    department = DepartmentSummarySerializer(read_only=True)
    submitter = UserSummarySerializer(read_only=True)
    main_type_name = serializers.CharField(source="main_type.name", read_only=True)
    subtype_name = serializers.CharField(source="subtype.name", read_only=True)
    classification_name = serializers.CharField(source="classification.name", read_only=True)
    sensitivity = serializers.CharField(source="classification.sensitivity", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    retention_status_label = serializers.CharField(source="get_retention_status_display", read_only=True)
    suggested_retention_display = serializers.CharField(read_only=True)

    class Meta:
        model = Document
        fields = [
            "id",
            "reference_number",
            "title",
            "status",
            "status_label",
            "department",
            "submitter",
            "main_type_name",
            "subtype_name",
            "classification_name",
            "sensitivity",
            "retention_status",
            "retention_status_label",
            "retention_review_date",
            "legal_hold",
            "suggested_retention_display",
            "created_at",
            "updated_at",
        ]


class DocumentDetailSerializer(serializers.ModelSerializer):
    department = DepartmentSummarySerializer(read_only=True)
    submitter = UserSummarySerializer(read_only=True)
    authorized_users = UserSummarySerializer(many=True, read_only=True)
    main_type_name = serializers.CharField(source="main_type.name", read_only=True)
    subtype_name = serializers.CharField(source="subtype.name", read_only=True)
    classification_name = serializers.CharField(source="classification.name", read_only=True)
    sensitivity = serializers.CharField(source="classification.sensitivity", read_only=True)
    visibility = serializers.CharField(source="classification.visibility", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    retention_status_label = serializers.CharField(source="get_retention_status_display", read_only=True)
    suggested_retention_display = serializers.CharField(read_only=True)
    retention_confirmed_by_name = serializers.CharField(
        source="retention_confirmed_by.display_name", read_only=True
    )
    files = DocumentFileSerializer(many=True, read_only=True)
    approvals = serializers.SerializerMethodField()
    retention_events = serializers.SerializerMethodField()
    current_workflow = serializers.SerializerMethodField()
    permissions = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = [
            "id",
            "reference_number",
            "title",
            "description",
            "other_description",
            "submitter",
            "department",
            "main_type",
            "main_type_name",
            "subtype",
            "subtype_name",
            "classification",
            "classification_name",
            "sensitivity",
            "visibility",
            "record_start_date",
            "record_end_date",
            "calendar_date",
            "authorized_users",
            "authorized_groups",
            "status",
            "status_label",
            "suggested_retention_base",
            "suggested_retention_years",
            "suggested_retention_text",
            "suggested_retention_display",
            "actual_retention_years",
            "retention_basis_type",
            "retention_basis_justification",
            "retention_start_date",
            "retention_review_date",
            "retention_status",
            "retention_status_label",
            "retention_confirmed_by",
            "retention_confirmed_by_name",
            "retention_confirmed_at",
            "legal_hold",
            "legal_hold_reason",
            "files",
            "approvals",
            "retention_events",
            "current_workflow",
            "permissions",
            "created_at",
            "updated_at",
        ]

    def get_approvals(self, obj):
        from apps.approvals.serializers import ApprovalSerializer

        return ApprovalSerializer(
            obj.approvals.select_related("step", "assignee_role", "decided_by").order_by("order", "id"),
            many=True,
        ).data

    def get_retention_events(self, obj):
        from apps.retention.serializers import RetentionEventSerializer

        return RetentionEventSerializer(
            obj.retention_events.select_related("actor").order_by("-created_at")[:50], many=True
        ).data

    def get_current_workflow(self, obj):
        instance = obj.workflow_instances.select_related("template", "current_step").order_by(
            "-started_at"
        ).first()
        if instance is None:
            return None
        return {
            "id": instance.id,
            "template": instance.template.name,
            "status": instance.status,
            "current_step": instance.current_step.name if instance.current_step else None,
            "started_at": instance.started_at,
            "completed_at": instance.completed_at,
        }

    def get_permissions(self, obj):
        request = self.context.get("request")
        if request is None:
            return {}
        user = request.user
        return {
            "can_edit": access.can_edit(user, obj),
            "can_download": access.can_download(user, obj),
            "can_manage_retention": access.can_manage_retention(user, obj),
            "can_submit": access.can_edit(user, obj) and user.has_permission_key("document.submit"),
            "can_request_disposal": user.has_permission_key("disposal.request")
            and obj.status == Document.Status.APPROVED
            and not obj.legal_hold
            and obj.retention_review_date is not None
            and obj.retention_review_date <= timezone.localdate(),
        }


class DocumentCreateSerializer(serializers.ModelSerializer):
    main_type = serializers.PrimaryKeyRelatedField(queryset=DocumentType.objects.filter(active=True))
    subtype = serializers.PrimaryKeyRelatedField(
        queryset=DocumentSubtype.objects.filter(active=True), allow_null=True, required=False
    )
    classification = serializers.PrimaryKeyRelatedField(queryset=Classification.objects.filter(active=True))
    department = serializers.PrimaryKeyRelatedField(
        queryset=Department.objects.filter(active=True), required=False
    )
    authorized_users = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(is_active=True), many=True, required=False
    )

    class Meta:
        model = Document
        fields = [
            "title",
            "description",
            "other_description",
            "department",
            "main_type",
            "subtype",
            "classification",
            "record_start_date",
            "record_end_date",
            "calendar_date",
            "authorized_users",
            "authorized_groups",
        ]

    def validate(self, attrs):
        request = self.context["request"]
        user = request.user
        department = attrs.get("department", getattr(self.instance, "department", None))
        if department is None:
            department = user.department
        if department is None:
            raise serializers.ValidationError({"department": "A department is required."})
        attrs["department"] = department

        if not (
            user.is_superuser
            or user.has_permission_key("system.configure")
            or user.department_id in (None, department.id)
        ):
            raise serializers.ValidationError({"department": "You can only register for your own department."})

        main_type = attrs.get("main_type", getattr(self.instance, "main_type", None))
        subtype = attrs.get("subtype", getattr(self.instance, "subtype", None))
        if subtype and main_type and subtype.main_type_id != main_type.id:
            raise serializers.ValidationError({"subtype": "The subtype does not belong to the selected type."})
        other_description = attrs.get("other_description", getattr(self.instance, "other_description", ""))
        if not subtype and not other_description and main_type and not main_type.allows_free_text:
            raise serializers.ValidationError({"subtype": "Select a subtype."})
        if not subtype and not other_description and main_type and main_type.allows_free_text:
            raise serializers.ValidationError(
                {"other_description": "Describe the record type when no subtype is selected."}
            )

        classification = attrs.get(
            "classification", getattr(self.instance, "classification", None)
        )
        authorized_users = attrs.get("authorized_users")
        if (
            classification
            and classification.requires_authorized_users
            and not authorized_users
            and not (self.instance and self.instance.authorized_users.exists())
        ):
            raise serializers.ValidationError(
                {"authorized_users": "This classification requires authorized users."}
            )

        start = attrs.get("record_start_date", getattr(self.instance, "record_start_date", None))
        end = attrs.get("record_end_date", getattr(self.instance, "record_end_date", None))
        if start and end and end < start:
            raise serializers.ValidationError({"record_end_date": "Record end date cannot be before the start date."})
        return attrs

    def create(self, validated_data):
        authorized_users = validated_data.pop("authorized_users", [])
        validated_data["submitter"] = self.context["request"].user
        document = Document(**validated_data)
        document.apply_suggested_retention()
        document.save()
        if authorized_users:
            document.authorized_users.set(authorized_users)
        return document

    def update(self, instance, validated_data):
        authorized_users = validated_data.pop("authorized_users", None)
        subtype_changed = (
            "subtype" in validated_data and validated_data.get("subtype") != instance.subtype
        )
        for key, value in validated_data.items():
            setattr(instance, key, value)
        if subtype_changed:
            instance.apply_suggested_retention()
        instance.save()
        if authorized_users is not None:
            instance.authorized_users.set(authorized_users)
        return instance
