from apps.common.views import AuditedModelViewSet, DeactivateInsteadOfDeleteMixin
from apps.workflows.models import WorkflowStep, WorkflowTemplate
from apps.workflows.serializers import WorkflowStepSerializer, WorkflowTemplateSerializer


class WorkflowTemplateViewSet(DeactivateInsteadOfDeleteMixin, AuditedModelViewSet):
    queryset = WorkflowTemplate.objects.select_related("main_type")
    serializer_class = WorkflowTemplateSerializer
    filterset_fields = ["active", "is_default", "main_type"]
    search_fields = ["name", "description"]
    usage_checks = ("instances", "steps")


class WorkflowStepViewSet(DeactivateInsteadOfDeleteMixin, AuditedModelViewSet):
    queryset = WorkflowStep.objects.select_related("template", "role")
    serializer_class = WorkflowStepSerializer
    filterset_fields = ["active", "template", "role"]
    search_fields = ["name"]
    ordering_fields = ["template", "order"]
    usage_checks = ("approvals",)
