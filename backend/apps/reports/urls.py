from django.urls import path

from apps.reports.views import DashboardView, DocumentExportView

urlpatterns = [
    path("reports/dashboard/", DashboardView.as_view(), name="reports-dashboard"),
    path("reports/documents-export/", DocumentExportView.as_view(), name="reports-documents-export"),
]
