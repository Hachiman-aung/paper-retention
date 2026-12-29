from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.accounts.permissions import PermissionMapMixin
from apps.disposal.models import DestructionRecord, DisposalRequest
from apps.disposal.serializers import (
    DestructionRecordSerializer,
    DisposalCreateSerializer,
    DisposalDecisionSerializer,
    DisposalRequestSerializer,
)
from apps.disposal.services import (
    decide_disposal,
    record_destruction,
    request_disposal as create_disposal_request,
)
from apps.documents import access


class DisposalRequestViewSet(PermissionMapMixin, viewsets.ModelViewSet):
    serializer_class = DisposalRequestSerializer
    permission_map = {"create": "disposal.request", "decide": "disposal.approve"}
    http_method_names = ["get", "post", "head", "options"]
    filterset_fields = ["status", "document"]
    ordering_fields = ["created_at", "decided_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        user = self.request.user
        queryset = DisposalRequest.objects.select_related(
            "document", "document__department", "requested_by", "decided_by"
        )
        if (
            user.is_superuser
            or user.has_permission_key("system.configure")
            or user.has_permission_key("audit.view")
            or user.has_permission_key("disposal.approve")
        ):
            return queryset
        return queryset.filter(
            Q(requested_by=user)
            | Q(document__department_id=user.department_id)
            | Q(document__submitter=user)
        ).distinct()

    def create(self, request, *args, **kwargs):
        document_id = request.data.get("document")
        if not document_id:
            raise ValidationError({"document": "Select a document."})
        document = get_object_or_404(
            access.visible_documents(request.user), pk=document_id
        )
        serializer = DisposalCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        disposal = create_disposal_request(
            document,
            request.user,
            reason=serializer.validated_data["reason"],
            supporting_info=serializer.validated_data.get("supporting_info", ""),
            request=request,
        )
        return Response(
            DisposalRequestSerializer(disposal, context=self.get_serializer_context()).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"])
    def decide(self, request, pk=None):
        disposal = self.get_object()
        serializer = DisposalDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        disposal = decide_disposal(
            disposal,
            request.user,
            approve=serializer.validated_data["approve"],
            reason=serializer.validated_data["reason"],
            request=request,
        )
        return Response(
            DisposalRequestSerializer(disposal, context=self.get_serializer_context()).data
        )


class DestructionRecordViewSet(
    PermissionMapMixin,
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    queryset = DestructionRecord.objects.select_related(
        "document", "disposal_request", "created_by"
    )
    serializer_class = DestructionRecordSerializer
    permission_map = {"create": "destruction.record"}
    filterset_fields = ["document", "disposal_request"]
    ordering = ["-created_at"]

    def get_queryset(self):
        user = self.request.user
        if (
            user.is_superuser
            or user.has_permission_key("system.configure")
            or user.has_permission_key("audit.view")
            or user.has_permission_key("disposal.approve")
        ):
            return super().get_queryset()
        return super().get_queryset().filter(
            Q(created_by=user) | Q(document__submitter=user)
        )

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        disposal = serializer.validated_data["disposal_request"]
        record = record_destruction(
            disposal,
            request.user,
            destruction_date=serializer.validated_data["destruction_date"],
            responsible_person=serializer.validated_data["responsible_person"],
            authorization_reference=serializer.validated_data["authorization_reference"],
            evidence=serializer.validated_data.get("evidence"),
            notes=serializer.validated_data.get("notes", ""),
            request=request,
        )
        return Response(self.get_serializer(record).data, status=status.HTTP_201_CREATED)
