from rest_framework.routers import DefaultRouter

from apps.documents.views import (
    ClassificationViewSet,
    DocumentSubtypeViewSet,
    DocumentTypeViewSet,
    DocumentViewSet,
)

router = DefaultRouter()
router.register("document-types", DocumentTypeViewSet, basename="document-type")
router.register("document-subtypes", DocumentSubtypeViewSet, basename="document-subtype")
router.register("classifications", ClassificationViewSet, basename="classification")
router.register("documents", DocumentViewSet, basename="document")

urlpatterns = router.urls
