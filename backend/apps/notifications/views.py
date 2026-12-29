from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit_logs.services import log_action
from apps.notifications.models import Notification, NotificationSetting
from apps.notifications.serializers import NotificationSerializer, NotificationSettingSerializer


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificationSerializer
    filterset_fields = ["is_read", "type_code", "document"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        return Notification.objects.filter(
            recipient=self.request.user, in_app_visible=True
        ).select_related("document", "recipient")

    @action(detail=False, methods=["get"], url_path="unread-count")
    def unread_count(self, request):
        count = self.get_queryset().filter(is_read=False).count()
        return Response({"count": count})

    @action(detail=True, methods=["post"], url_path="mark-read")
    def mark_read(self, request, pk=None):
        notification = self.get_object()
        if not notification.is_read:
            notification.is_read = True
            notification.save(update_fields=["is_read"])
        return Response(self.get_serializer(notification).data)

    @action(detail=False, methods=["post"], url_path="mark-all-read")
    def mark_all_read(self, request):
        updated = self.get_queryset().filter(is_read=False).update(is_read=True)
        return Response({"updated": updated}, status=status.HTTP_200_OK)


class NotificationSettingsView(APIView):
    def get_instance(self):
        return NotificationSetting.load()

    def get(self, request):
        if not request.user.has_permission_key("system.configure"):
            raise PermissionDenied("You cannot view notification settings.")
        return Response(NotificationSettingSerializer(self.get_instance()).data)

    def patch(self, request):
        if not request.user.has_permission_key("system.configure"):
            raise PermissionDenied("You cannot change notification settings.")
        instance = self.get_instance()
        serializer = NotificationSettingSerializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_action(
            action="notifications.settings_updated",
            actor=request.user,
            entity=instance,
            request=request,
            details=serializer.data,
        )
        return Response(serializer.data)
