from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.notifications.views import NotificationSettingsView, NotificationViewSet

router = DefaultRouter()
router.register("notifications", NotificationViewSet, basename="notification")

urlpatterns = [
    path("notification-settings/", NotificationSettingsView.as_view(), name="notification-settings"),
] + router.urls
