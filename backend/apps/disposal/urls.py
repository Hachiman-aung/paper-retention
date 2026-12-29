from rest_framework.routers import DefaultRouter

from apps.disposal.views import DestructionRecordViewSet, DisposalRequestViewSet

router = DefaultRouter()
router.register("disposal-requests", DisposalRequestViewSet, basename="disposal-request")
router.register("destruction-records", DestructionRecordViewSet, basename="destruction-record")

urlpatterns = router.urls
