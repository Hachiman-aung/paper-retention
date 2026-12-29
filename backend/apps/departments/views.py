from rest_framework import filters

from apps.common.views import AuditedModelViewSet, DeactivateInsteadOfDeleteMixin
from apps.departments.models import Department
from apps.departments.serializers import DepartmentSerializer


class DepartmentViewSet(DeactivateInsteadOfDeleteMixin, AuditedModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    filterset_fields = ["active"]
    search_fields = ["name", "code", "description"]
    ordering_fields = ["name", "created_at"]
    usage_checks = ("documents", "users", "group_mappings")
