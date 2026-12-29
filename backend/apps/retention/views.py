from django.db.models import F, Q
from rest_framework import generics, viewsets
from rest_framework.exceptions import PermissionDenied

from apps.accounts.permissions import PermissionMapMixin
from apps.documents import access
from apps.documents.models import Document
from apps.documents.serializers import DocumentListSerializer
from apps.retention.models import RetentionEvent
from apps.retention.serializers import RetentionEventSerializer


class RetentionQueueView(generics.ListAPIView):
    serializer_class = DocumentListSerializer

    def get_queryset(self):
        user = self.request.user
        if not (
            user.has_permission_key("retention.configure")
            or user.has_permission_key("audit.view")
        ):
            raise PermissionDenied("You cannot view the retention register.")
        params = self.request.query_params
        queryset = access.visible_documents(user).filter(
            status__in=[
                Document.Status.APPROVED,
                Document.Status.DISPOSAL_REQUESTED,
                Document.Status.DISPOSAL_APPROVED,
            ]
        )
        retention_status = params.get("retention_status")
        if retention_status:
            queryset = queryset.filter(retention_status=retention_status)
        legal_hold = params.get("legal_hold")
        if legal_hold in {"1", "true", "yes", "0", "false", "no"}:
            queryset = queryset.filter(legal_hold=legal_hold in {"1", "true", "yes"})
        department = params.get("department")
        if department:
            queryset = queryset.filter(department_id=department)
        search = params.get("search")
        if search:
            queryset = queryset.filter(
                Q(reference_number__icontains=search)
                | Q(title__icontains=search)
                | Q(description__icontains=search)
            )
        return queryset.order_by(F("retention_review_date").asc(nulls_last=True), "-created_at")


class RetentionEventViewSet(PermissionMapMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = RetentionEventSerializer
    required_permission = "retention.configure"
    filterset_fields = ["document", "event_type", "actor"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        return (
            RetentionEvent.objects.filter(
                document__in=access.visible_documents(self.request.user)
            )
            .select_related("document", "actor")
            .distinct()
        )
