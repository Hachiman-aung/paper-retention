from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.accounts.views import (
    ADGroupMappingViewSet,
    MeView,
    MyPreferencesView,
    RoleViewSet,
    UserViewSet,
)

router = DefaultRouter()
router.register("roles", RoleViewSet, basename="role")
router.register("ad-group-mappings", ADGroupMappingViewSet, basename="ad-group-mapping")
router.register("users", UserViewSet, basename="user")

urlpatterns = [
    path("auth/me/", MeView.as_view(), name="auth-me"),
    path("auth/preferences/", MyPreferencesView.as_view(), name="auth-preferences"),
] + router.urls
