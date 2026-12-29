from rest_framework.routers import DefaultRouter

from apps.workflows.views import WorkflowStepViewSet, WorkflowTemplateViewSet

router = DefaultRouter()
router.register("workflow-templates", WorkflowTemplateViewSet, basename="workflow-template")
router.register("workflow-steps", WorkflowStepViewSet, basename="workflow-step")

urlpatterns = router.urls
