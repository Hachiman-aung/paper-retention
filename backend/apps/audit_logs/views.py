import csv

import django_filters
from django.http import HttpResponse
from rest_framework import viewsets
from rest_framework.decorators import action

from apps.accounts.permissions import PermissionMapMixin
from apps.audit_logs.models import AuditLog
from apps.audit_logs.serializers import AuditLogSerializer
from apps.audit_logs.services import log_action


class AuditLogFilter(django_filters.FilterSet):
    date_from = django_filters.DateTimeFilter(field_name="created_at", lookup_expr="gte")
    date_to = django_filters.DateTimeFilter(field_name="created_at", lookup_expr="lte")

    class Meta:
        model = AuditLog
        fields = ["action", "actor", "document", "entity_type", "entity_id"]


class AuditLogViewSet(PermissionMapMixin, viewsets.ReadOnlyModelViewSet):
    queryset = AuditLog.objects.select_related("actor", "document")
    serializer_class = AuditLogSerializer
    required_permission = "audit.view"
    filterset_class = AuditLogFilter
    search_fields = ["action", "entity_type", "actor__username", "document__reference_number"]
    ordering_fields = ["created_at", "action"]
    ordering = ["-created_at"]

    @action(detail=False, methods=["get"])
    def export(self, request):
        queryset = self.filter_queryset(self.get_queryset())[:10000]
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="audit-log.csv"'
        writer = csv.writer(response)
        writer.writerow(
            [
                "created_at",
                "actor",
                "action",
                "entity_type",
                "entity_id",
                "document_reference",
                "ip_address",
                "details",
            ]
        )
        for entry in queryset:
            writer.writerow(
                [
                    entry.created_at.isoformat(),
                    entry.actor.username if entry.actor else "",
                    entry.action,
                    entry.entity_type,
                    entry.entity_id,
                    entry.document.reference_number if entry.document else "",
                    entry.ip_address or "",
                    entry.details,
                ]
            )
        log_action(
            action="audit.exported",
            actor=request.user,
            request=request,
            details={"rows": min(queryset.count(), 10000)},
        )
        return response
