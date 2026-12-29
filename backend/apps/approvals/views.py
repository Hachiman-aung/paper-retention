from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from apps.accounts.permissions import PermissionMapMixin
from apps.approvals.models import Approval
from apps.approvals.serializers import ApprovalSerializer, DecisionSerializer
from apps.approvals.services import can_decide, decide_approval


def approvals_for_user(user):
    queryset = Approval.objects.select_related(
        "document",
        "document__department",
        "step",
        "assignee_role",
        "decided_by",
    )
    if user.is_superuser or user.has_permission_key("system.configure") or user.has_permission_key(
        "audit.view"
    ):
        return queryset
    condition = Q(decided_by=user) | Q(document__submitter=user)
    if user.role_id:
        condition |= Q(assignee_role_id=user.role_id, step__scope_to_department=False)
        if user.department_id:
            condition |= Q(
                assignee_role_id=user.role_id,
                step__scope_to_department=True,
                document__department_id=user.department_id,
            )
    return queryset.filter(condition)


class ApprovalViewSet(PermissionMapMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = ApprovalSerializer
    permission_map = {"decide": "document.approve"}
    filterset_fields = ["decision", "document", "assignee_role"]
    ordering_fields = ["created_at", "decided_at", "order"]
    ordering = ["-created_at"]

    def get_queryset(self):
        queryset = approvals_for_user(self.request.user)
        mine = self.request.query_params.get("mine")
        if mine in {"1", "true", "yes"}:
            condition = Q(assignee_role=self.request.user.role, decision=Approval.Decision.PENDING)
            if self.request.user.department_id:
                condition &= (
                    Q(step__scope_to_department=False)
                    | Q(document__department_id=self.request.user.department_id)
                )
            else:
                condition &= Q(step__scope_to_department=False)
            queryset = queryset.filter(condition)
        return queryset.distinct()

    @action(detail=True, methods=["post"])
    def decide(self, request, pk=None):
        approval = get_object_or_404(Approval, pk=pk)
        if not can_decide(request.user, approval):
            raise PermissionDenied("You are not the assigned reviewer for this step.")
        serializer = DecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        decide_approval(
            approval,
            actor=request.user,
            decision=serializer.validated_data["decision"],
            comment=serializer.validated_data.get("comment", ""),
            retention_data=serializer.retention_payload(),
            request=request,
        )
        approval.refresh_from_db()
        return Response(ApprovalSerializer(approval).data)
