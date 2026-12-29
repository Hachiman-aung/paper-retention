from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import ADGroupMapping, Role, User
from apps.accounts.permissions import PermissionMapMixin
from apps.accounts.serializers import (
    ADGroupMappingSerializer,
    AdminUserSerializer,
    MeSerializer,
    PreferenceSerializer,
    RoleSerializer,
    UserSummarySerializer,
)
from apps.audit_logs.services import log_action
from apps.common.views import AuditedModelViewSet, DeactivateInsteadOfDeleteMixin


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(MeSerializer(request.user).data)


class MyPreferencesView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request):
        serializer = PreferenceSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_action(
            action="user.preferences_updated",
            actor=request.user,
            entity=request.user,
            request=request,
            details=serializer.data,
        )
        return Response(MeSerializer(request.user).data)


class RoleViewSet(DeactivateInsteadOfDeleteMixin, AuditedModelViewSet):
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    filterset_fields = ["active"]
    search_fields = ["name", "code", "description"]
    usage_checks = ("users", "workflow_steps", "approvals", "group_mappings")


class ADGroupMappingViewSet(AuditedModelViewSet):
    queryset = ADGroupMapping.objects.select_related("role", "department")
    serializer_class = ADGroupMappingSerializer
    required_permission = "system.configure"
    filterset_fields = ["active", "role", "department"]
    search_fields = ["group_name"]
    ordering_fields = ["group_name", "created_at"]


class UserViewSet(
    PermissionMapMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    queryset = User.objects.select_related("role", "department").order_by("username")
    filterset_fields = ["role", "department", "is_active"]
    search_fields = ["username", "first_name", "last_name", "email"]
    ordering_fields = ["username", "date_joined"]
    http_method_names = ["get", "patch", "head", "options"]
    permission_map = {"update": "system.configure", "partial_update": "system.configure"}

    def get_serializer_class(self):
        if self.action in {"update", "partial_update"}:
            return AdminUserSerializer
        if self.request.user.has_permission_key("system.configure"):
            return AdminUserSerializer
        return UserSummarySerializer

    def perform_update(self, serializer):
        instance = serializer.save()
        log_action(
            action="user.updated",
            actor=self.request.user,
            entity=instance,
            request=self.request,
            details=serializer.data,
        )
