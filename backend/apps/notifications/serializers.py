from rest_framework import serializers

from apps.notifications.models import Notification, NotificationSetting


class NotificationSerializer(serializers.ModelSerializer):
    link = serializers.CharField(read_only=True)
    document_reference = serializers.CharField(source="document.reference_number", read_only=True)
    recipient_name = serializers.CharField(source="recipient.display_name", read_only=True)

    class Meta:
        model = Notification
        fields = [
            "id",
            "recipient",
            "recipient_name",
            "type_code",
            "title",
            "message",
            "document",
            "document_reference",
            "workflow_step",
            "is_read",
            "email_status",
            "link",
            "created_at",
            "sent_at",
            "failure_message",
        ]
        read_only_fields = fields


class NotificationSettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationSetting
        fields = [
            "email_enabled",
            "in_app_enabled",
            "reminder_days_before",
            "overdue_days",
            "sender_email",
            "digest_mode",
            "role_event_matrix",
            "updated_at",
        ]
