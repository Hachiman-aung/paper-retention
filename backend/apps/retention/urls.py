from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.retention.views import RetentionEventViewSet, RetentionQueueView

router = DefaultRouter()
router.register("retention-events", RetentionEventViewSet, basename="retention-event")

urlpatterns = [
    path("retention/", RetentionQueueView.as_view(), name="retention-queue"),
] + router.urls
