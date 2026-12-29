import django_filters
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from apps.accounts.permissions import PermissionMapMixin
from apps.audit_logs.services import log_action
from apps.common.views import AuditedModelViewSet, DeactivateInsteadOfDeleteMixin
from apps.disposal.serializers import DisposalCreateSerializer, DisposalRequestSerializer
from apps.disposal.services import request_disposal as create_disposal_request
from apps.documents import access
from apps.documents.models import Classification, Document, DocumentFile, DocumentSubtype, DocumentType
from apps.documents.serializers import (
    ClassificationSerializer,
    DocumentCreateSerializer,
    DocumentDetailSerializer,
    DocumentFileSerializer,
    DocumentListSerializer,
    DocumentSubtypeSerializer,
    DocumentTypeSerializer,
)
from apps.documents.validators import checksum_sha256, scan_file, validate_upload
from apps.retention.serializers import (
    LegalHoldSerializer,
    RetentionConfirmSerializer,
    RetentionEndSerializer,
    RetentionExtendSerializer,
)
from apps.retention.services import (
    confirm_retention,
    end_retention,
    extend_retention,
    set_legal_hold,
)
from apps.workflows.services import start_workflow


class DocumentFilter(django_filters.FilterSet):
    created_after = django_filters.DateFilter(field_name="created_at", lookup_expr="date__gte")
    created_before = django_filters.DateFilter(field_name="created_at", lookup_expr="date__lte")
    review_before = django_filters.DateFilter(field_name="retention_review_date", lookup_expr="lte")

    class Meta:
        model = Document
        fields = [
            "status",
            "department",
            "main_type",
            "subtype",
            "classification",
            "submitter",
            "legal_hold",
            "retention_status",
        ]


class DocumentTypeViewSet(DeactivateInsteadOfDeleteMixin, AuditedModelViewSet):
    queryset = DocumentType.objects.all()
    serializer_class = DocumentTypeSerializer
    filterset_fields = ["active", "allows_free_text"]
    search_fields = ["name", "code", "description"]
    ordering_fields = ["name", "created_at"]
    usage_checks = ("documents", "subtypes", "workflow_templates")


class DocumentSubtypeViewSet(DeactivateInsteadOfDeleteMixin, AuditedModelViewSet):
    queryset = DocumentSubtype.objects.select_related("main_type")
    serializer_class = DocumentSubtypeSerializer
    filterset_fields = ["active", "main_type"]
    search_fields = ["name", "code", "description"]
    ordering_fields = ["name", "created_at"]
    usage_checks = ("documents",)


class ClassificationViewSet(DeactivateInsteadOfDeleteMixin, AuditedModelViewSet):
    queryset = Classification.objects.all()
    serializer_class = ClassificationSerializer
    filterset_fields = ["active", "sensitivity", "requires_authorized_users"]
    search_fields = ["name", "code", "visibility"]
    ordering_fields = ["name", "sensitivity"]
    usage_checks = ("documents",)


class DocumentViewSet(PermissionMapMixin, viewsets.ModelViewSet):
    permission_map = {
        "create": "document.create",
        "update": "document.edit",
        "partial_update": "document.edit",
        "destroy": "system.configure",
        "submit_for_review": "document.submit",
        "set_retention": "retention.configure",
        "extend_retention": "retention.extend",
        "legal_hold": "retention.configure",
        "end_retention": "retention.configure",
        "request_disposal": "disposal.request",
        "download": "document.download",
        "upload_file": "document.edit",
    }
    filterset_class = DocumentFilter
    search_fields = ["reference_number", "title", "description", "submitter__username", "other_description"]
    ordering_fields = ["created_at", "reference_number", "retention_review_date", "status"]
    ordering = ["-created_at"]

    def get_queryset(self):
        queryset = access.visible_documents(self.request.user)
        if self.action == "retrieve":
            queryset = queryset.prefetch_related(
                "files", "authorized_users", "retention_events", "approvals"
            )
        return queryset

    def get_serializer_class(self):
        if self.action in {"create", "update", "partial_update"}:
            return DocumentCreateSerializer
        if self.action == "list":
            return DocumentListSerializer
        return DocumentDetailSerializer

    def _detail(self, document):
        return DocumentDetailSerializer(document, context=self.get_serializer_context())

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        document = serializer.save()
        log_action(
            action="document.registered",
            actor=request.user,
            entity=document,
            document=document,
            details={"reference_number": document.reference_number},
            request=request,
        )
        return Response(self._detail(document).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        if not access.can_edit(request.user, instance):
            raise PermissionDenied("Only the submitter can edit this document while it is a draft or returned.")
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        document = serializer.save()
        log_action(
            action="document.updated",
            actor=request.user,
            entity=document,
            document=document,
            details={"reference_number": document.reference_number},
            request=request,
        )
        return Response(self._detail(document).data)

    def destroy(self, request, *args, **kwargs):
        document = self.get_object()
        document.is_deleted = True
        document.save(update_fields=["is_deleted", "updated_at"])
        log_action(
            action="document.deleted",
            actor=request.user,
            entity=document,
            document=document,
            request=request,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"])
    def submit_for_review(self, request, pk=None):
        document = self.get_object()
        if document.submitter_id != request.user.id and not request.user.is_superuser:
            raise PermissionDenied("Only the submitter can submit this document.")
        if document.status not in [Document.Status.DRAFT, Document.Status.RETURNED]:
            raise ValidationError("Only draft or returned documents can be submitted for review.")
        start_workflow(document, request.user, request=request)
        document.refresh_from_db()
        return Response(self._detail(document).data)

    @action(detail=True, methods=["post"], url_path="set-retention")
    def set_retention(self, request, pk=None):
        document = self.get_object()
        if not access.can_manage_retention(request.user, document):
            raise PermissionDenied("You cannot configure retention for this document.")
        serializer = RetentionConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        event_type = None
        if document.actual_retention_years:
            from apps.retention.models import RetentionEvent

            event_type = RetentionEvent.EventType.CHANGED
        confirm_retention(
            document,
            request.user,
            years=data["actual_retention_years"],
            basis_type=data["retention_basis_type"],
            justification=data["retention_basis_justification"],
            start_date=data.get("retention_start_date"),
            reason=data.get("reason", ""),
            request=request,
            event_type=event_type or "confirmed",
        )
        document.refresh_from_db()
        return Response(self._detail(document).data)

    @action(detail=True, methods=["post"], url_path="extend-retention")
    def extend_retention(self, request, pk=None):
        document = self.get_object()
        if not access.can_manage_retention(request.user, document):
            raise PermissionDenied("You cannot configure retention for this document.")
        serializer = RetentionExtendSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        extend_retention(
            document,
            request.user,
            additional_years=serializer.validated_data["additional_years"],
            reason=serializer.validated_data["reason"],
            request=request,
        )
        document.refresh_from_db()
        return Response(self._detail(document).data)

    @action(detail=True, methods=["post"], url_path="legal-hold")
    def legal_hold(self, request, pk=None):
        document = self.get_object()
        if not access.can_manage_retention(request.user, document):
            raise PermissionDenied("You cannot configure retention for this document.")
        serializer = LegalHoldSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        set_legal_hold(
            document,
            request.user,
            held=serializer.validated_data["held"],
            reason=serializer.validated_data.get("reason", ""),
            request=request,
        )
        document.refresh_from_db()
        return Response(self._detail(document).data)

    @action(detail=True, methods=["post"], url_path="end-retention")
    def end_retention(self, request, pk=None):
        document = self.get_object()
        if not access.can_manage_retention(request.user, document):
            raise PermissionDenied("You cannot configure retention for this document.")
        serializer = RetentionEndSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        end_retention(
            document,
            request.user,
            reason=serializer.validated_data["reason"],
            request=request,
        )
        document.refresh_from_db()
        return Response(self._detail(document).data)

    @action(detail=True, methods=["post"], url_path="request-disposal")
    def request_disposal(self, request, pk=None):
        document = self.get_object()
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

    @action(detail=True, methods=["post"], url_path="upload-file")
    def upload_file(self, request, pk=None):
        document = self.get_object()
        if not (
            access.can_edit(request.user, document)
            or request.user.has_permission_key("system.configure")
            or request.user.is_superuser
        ):
            raise PermissionDenied("You cannot add files to this document.")
        if document.status == Document.Status.CLOSED:
            raise ValidationError("Closed records cannot receive new files.")
        upload = request.FILES.get("file")
        if upload is None:
            raise ValidationError({"file": "No file was provided."})
        name, _ = validate_upload(upload)
        checksum = checksum_sha256(upload)
        scan_status = scan_file(upload)
        if scan_status == "infected":
            raise ValidationError({"file": "The uploaded file failed the malware scan."})
        version = (document.files.order_by("-version").values_list("version", flat=True).first() or 0) + 1
        document_file = DocumentFile.objects.create(
            document=document,
            file=upload,
            original_name=name,
            mime_type=getattr(upload, "content_type", "") or "",
            size=upload.size,
            checksum_sha256=checksum,
            version=version,
            scan_status=scan_status,
            uploaded_by=request.user,
        )
        log_action(
            action="document.file_uploaded",
            actor=request.user,
            entity=document_file,
            document=document,
            details={
                "file": name,
                "version": version,
                "checksum_sha256": checksum,
                "scan_status": scan_status,
            },
            request=request,
        )
        return Response(
            DocumentFileSerializer(document_file, context=self.get_serializer_context()).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        document = self.get_object()
        if not access.can_download(request.user, document):
            raise PermissionDenied("You cannot download files for this document.")
        file_id = request.query_params.get("file")
        document_file = document.files.order_by("-version").first()
        if file_id:
            document_file = document.files.filter(pk=file_id).first()
        if document_file is None:
            raise ValidationError("No matching file was found.")
        log_action(
            action="document.downloaded",
            actor=request.user,
            entity=document_file,
            document=document,
            details={"file": document_file.original_name, "file_id": document_file.id},
            request=request,
        )
        url = document_file.file.url
        if not url.startswith("http"):
            url = request.build_absolute_uri(url)
        return Response(
            {
                "url": url,
                "name": document_file.original_name,
                "checksum_sha256": document_file.checksum_sha256,
            }
        )
