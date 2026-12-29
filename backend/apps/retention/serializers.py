from rest_framework import serializers

from apps.documents.models import Document
from apps.retention.models import RetentionEvent


class RetentionEventSerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source="actor.display_name", read_only=True)
    event_type_label = serializers.CharField(source="get_event_type_display", read_only=True)
    document_reference = serializers.CharField(source="document.reference_number", read_only=True)

    class Meta:
        model = RetentionEvent
        fields = [
            "id",
            "document",
            "document_reference",
            "event_type",
            "event_type_label",
            "reason",
            "previous_values",
            "new_values",
            "actor",
            "actor_name",
            "created_at",
        ]


class RetentionConfirmSerializer(serializers.Serializer):
    actual_retention_years = serializers.IntegerField(min_value=1, max_value=200)
    retention_basis_type = serializers.ChoiceField(choices=Document.BasisType.choices)
    retention_basis_justification = serializers.CharField(allow_blank=False)
    retention_start_date = serializers.DateField(required=False, allow_null=True)
    reason = serializers.CharField(required=False, allow_blank=True)


class RetentionExtendSerializer(serializers.Serializer):
    additional_years = serializers.IntegerField(min_value=1, max_value=200)
    reason = serializers.CharField(allow_blank=False)


class LegalHoldSerializer(serializers.Serializer):
    held = serializers.BooleanField()
    reason = serializers.CharField(required=False, allow_blank=True)


class RetentionEndSerializer(serializers.Serializer):
    reason = serializers.CharField(allow_blank=False)
