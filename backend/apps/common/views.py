from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.accounts.permissions import PermissionMapMixin
from apps.audit_logs.services import log_action


class AuditedModelViewSet(PermissionMapMixin, viewsets.ModelViewSet):
    def perform_create(self, serializer):
        instance = serializer.save()
        log_action(
            action=f"{instance._meta.model_name}.created",
            actor=self.request.user,
            entity=instance,
            request=self.request,
        )

    def perform_update(self, serializer):
        instance = serializer.save()
        log_action(
            action=f"{instance._meta.model_name}.updated",
            actor=self.request.user,
            entity=instance,
            request=self.request,
            details={"data": serializer.data},
        )


class DeactivateInsteadOfDeleteMixin:
    usage_checks = ()

    def usage_count(self, instance):
        return sum(getattr(instance, relation).count() for relation in self.usage_checks)

    def _audit_model_change(self, action_name, instance):
        log_action(
            action=f"{instance._meta.model_name}.{action_name}",
            actor=self.request.user,
            entity=instance,
            request=self.request,
        )

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if self.usage_count(instance) > 0:
            if not hasattr(instance, "active"):
                return Response(
                    {"detail": "This item is in use and cannot be deleted."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            instance.active = False
            update_fields = ["active"]
            if any(field.name == "updated_at" for field in instance._meta.fields):
                update_fields.append("updated_at")
            instance.save(update_fields=update_fields)
            self._audit_model_change("deactivated", instance)
            return Response(status=status.HTTP_204_NO_CONTENT)
        self._audit_model_change("deleted", instance)
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        instance = self.get_object()
        if not hasattr(instance, "active"):
            return Response(
                {"detail": "This item cannot be activated."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        instance.active = True
        update_fields = ["active"]
        if any(field.name == "updated_at" for field in instance._meta.fields):
            update_fields.append("updated_at")
        instance.save(update_fields=update_fields)
        self._audit_model_change("activated", instance)
        return Response(self.get_serializer(instance).data)
