from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.db import connection
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework_simplejwt.views import TokenBlacklistView, TokenObtainPairView, TokenRefreshView


def health(request):
    healthy = True
    try:
        connection.ensure_connection()
    except Exception:
        healthy = False
    return JsonResponse(
        {"status": "ok" if healthy else "degraded", "database": healthy},
        status=200 if healthy else 503,
    )


urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", health, name="health"),
    path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/token/blacklist/", TokenBlacklistView.as_view(), name="token_blacklist"),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
    path("api/", include("apps.accounts.urls")),
    path("api/", include("apps.departments.urls")),
    path("api/", include("apps.documents.urls")),
    path("api/", include("apps.workflows.urls")),
    path("api/", include("apps.approvals.urls")),
    path("api/", include("apps.retention.urls")),
    path("api/", include("apps.disposal.urls")),
    path("api/", include("apps.notifications.urls")),
    path("api/", include("apps.audit_logs.urls")),
    path("api/", include("apps.reports.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
