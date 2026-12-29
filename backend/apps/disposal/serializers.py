from rest_framework import serializers

from apps.disposal.models import DestructionRecord, DisposalRequest
from apps.documents.serializers import DocumentListSerializer
from apps.documents.validators import validate_upload


class DisposalRequestSerializer(serializers.ModelSerializer):
    document_detail = DocumentListSerializer(source="document", read_only=True)
    requested_by_name = serializers.CharField(source="requested_by.display_name", read_only=True)
    decided_by_name = serializers.CharField(source="decided_by.display_name", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    document_reference = serializers.CharField(source="document.reference_number", read_only=True)
    document_title = serializers.CharField(source="document.title", read_only=True)

    class Meta:
        model = DisposalRequest
        fields = [
            "id",
            "document",
            "document_reference",
            "document_title",
            "document_detail",
            "requested_by",
            "requested_by_name",
            "reason",
            "supporting_info",
            "status",
            "status_label",
            "decided_by",
            "decided_by_name",
            "decision_reason",
            "decided_at",
            "ip_address",
            "created_at",
        ]
        read_only_fields = [
            "document",
            "requested_by",
            "status",
            "decided_by",
            "decision_reason",
            "decided_at",
            "ip_address",
        ]


class DisposalCreateSerializer(serializers.Serializer):
    reason = serializers.CharField(allow_blank=False)
    supporting_info = serializers.CharField(required=False, allow_blank=True)


class DisposalDecisionSerializer(serializers.Serializer):
    approve = serializers.BooleanField()
    reason = serializers.CharField(allow_blank=False)


class DestructionRecordSerializer(serializers.ModelSerializer):
    document_reference = serializers.CharField(source="document.reference_number", read_only=True)
    document_title = serializers.CharField(source="document.title", read_only=True)
    created_by_name = serializers.CharField(source="created_by.display_name", read_only=True)
    evidence_url = serializers.SerializerMethodField()

    class Meta:
        model = DestructionRecord
        fields = [
            "id",
            "disposal_request",
            "document",
            "document_reference",
            "document_title",
            "destruction_date",
            "responsible_person",
            "authorization_reference",
            "evidence",
            "evidence_url",
            "notes",
            "created_by",
            "created_by_name",
            "created_at",
        ]
        read_only_fields = ["document", "created_by"]

    def validate_evidence(self, value):
        if value:
            validate_upload(value)
        return value

    def get_evidence_url(self, obj):
        if not obj.evidence:
            return ""
        request = self.context.get("request")
        url = obj.evidence.url
        if request is not None and not url.startswith("http"):
            return request.build_absolute_uri(url)
        return url
