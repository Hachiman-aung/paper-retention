from rest_framework import serializers

from apps.approvals.models import Approval
from apps.documents.models import Document


class ApprovalSerializer(serializers.ModelSerializer):
    step_name = serializers.CharField(source="step.name", read_only=True)
    assignee_role_name = serializers.CharField(source="assignee_role.name", read_only=True)
    decided_by_name = serializers.CharField(source="decided_by.display_name", read_only=True)
    decision_label = serializers.CharField(source="get_decision_display", read_only=True)
    document_reference = serializers.CharField(source="document.reference_number", read_only=True)
    document_title = serializers.CharField(source="document.title", read_only=True)
    document_department = serializers.CharField(source="document.department.name", read_only=True)
    suggested_retention_display = serializers.CharField(
        source="document.suggested_retention_display", read_only=True
    )
    document_status = serializers.CharField(source="document.status", read_only=True)

    class Meta:
        model = Approval
        fields = [
            "id",
            "document",
            "document_reference",
            "document_title",
            "document_department",
            "document_status",
            "suggested_retention_display",
            "workflow_instance",
            "step",
            "step_name",
            "order",
            "assignee_role",
            "assignee_role_name",
            "decision",
            "decision_label",
            "comment",
            "decided_by",
            "decided_by_name",
            "decided_at",
            "ip_address",
            "created_at",
        ]


class DecisionSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(
        choices=[Approval.Decision.APPROVED, Approval.Decision.REJECTED, Approval.Decision.RETURNED]
    )
    comment = serializers.CharField(required=False, allow_blank=True)
    actual_retention_years = serializers.IntegerField(
        required=False, allow_null=True, min_value=1, max_value=200
    )
    retention_basis_type = serializers.ChoiceField(
        choices=Document.BasisType.choices, required=False, allow_blank=True
    )
    retention_basis_justification = serializers.CharField(required=False, allow_blank=True)
    retention_start_date = serializers.DateField(required=False, allow_null=True)

    def validate(self, attrs):
        if attrs["decision"] != Approval.Decision.APPROVED and not attrs.get("comment", "").strip():
            raise serializers.ValidationError({"comment": "A reason is required."})
        return attrs

    def retention_payload(self):
        keys = {
            "actual_retention_years",
            "retention_basis_type",
            "retention_basis_justification",
            "retention_start_date",
        }
        if not keys & set(self.validated_data):
            return None
        return {
            "actual_retention_years": self.validated_data.get("actual_retention_years"),
            "retention_basis_type": self.validated_data.get("retention_basis_type"),
            "retention_basis_justification": self.validated_data.get(
                "retention_basis_justification", ""
            ),
            "retention_start_date": self.validated_data.get("retention_start_date"),
        }
