import csv
from datetime import timedelta

from django.db.models import Count
from django.db.models.functions import TruncMonth
from django.http import HttpResponse
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.approvals.models import Approval
from apps.approvals.views import approvals_for_user
from apps.audit_logs.services import log_action
from apps.documents import access
from apps.documents.models import Document
from apps.documents.serializers import DocumentListSerializer
from apps.notifications.models import Notification


class DashboardView(APIView):
    def get(self, request):
        user = request.user
        queryset = access.visible_documents(user)
        today = timezone.localdate()
        status_counts = {
            row["status"]: row["count"]
            for row in queryset.values("status").annotate(count=Count("id"))
        }
        department_counts = [
            {"department": row["department__name"] or "Unassigned", "count": row["count"]}
            for row in queryset.values("department__name").annotate(count=Count("id"))
        ]
        start = timezone.now() - timedelta(days=180)
        monthly = [
            {"month": row["month"].strftime("%Y-%m"), "count": row["count"]}
            for row in queryset.filter(created_at__gte=start)
            .annotate(month=TruncMonth("created_at"))
            .values("month")
            .annotate(count=Count("id"))
            .order_by("month")
        ]
        pending = approvals_for_user(user).filter(decision=Approval.Decision.PENDING)
        retention_due = queryset.filter(
            status=Document.Status.APPROVED,
            retention_review_date__isnull=False,
            retention_review_date__lte=today,
            legal_hold=False,
        )
        recent = queryset.order_by("-created_at")[:5]
        return Response(
            {
                "total_documents": queryset.count(),
                "by_status": status_counts,
                "by_department": department_counts,
                "monthly": monthly,
                "pending_approvals": pending.count(),
                "retention_due": retention_due.count(),
                "eligible_for_disposal": retention_due.filter(
                    retention_status__in=[
                        Document.RetentionStatus.ACTIVE,
                        Document.RetentionStatus.EXTENDED,
                        Document.RetentionStatus.ELIGIBLE,
                    ]
                ).count(),
                "legal_holds": queryset.filter(legal_hold=True).count(),
                "unread_notifications": Notification.objects.filter(
                    recipient=user, is_read=False, in_app_visible=True
                ).count(),
                "recent_documents": DocumentListSerializer(recent, many=True).data,
            }
        )


class DocumentExportView(APIView):
    def get(self, request):
        queryset = access.visible_documents(request.user).select_related(
            "department", "main_type", "subtype", "classification", "submitter"
        )[:10000]
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="document-register.csv"'
        writer = csv.writer(response)
        writer.writerow(
            [
                "Reference",
                "Title",
                "Department",
                "Type",
                "Subtype",
                "Classification",
                "Status",
                "Submitter",
                "Created",
                "Suggested retention",
                "Actual retention (years)",
                "Retention basis",
                "Retention start",
                "Retention review",
                "Retention status",
                "Legal hold",
            ]
        )
        for document in queryset:
            writer.writerow(
                [
                    document.reference_number,
                    document.title,
                    document.department.name,
                    document.main_type.name,
                    document.subtype.name if document.subtype else "",
                    document.classification.name,
                    document.get_status_display(),
                    document.submitter.display_name,
                    document.created_at.isoformat(),
                    document.suggested_retention_display,
                    document.actual_retention_years or "",
                    document.retention_basis_type,
                    document.retention_start_date or "",
                    document.retention_review_date or "",
                    document.get_retention_status_display(),
                    "Yes" if document.legal_hold else "No",
                ]
            )
        log_action(
            action="reports.documents_exported",
            actor=request.user,
            request=request,
            details={"rows": queryset.count()},
        )
        return response
