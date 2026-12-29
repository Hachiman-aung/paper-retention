from rest_framework.permissions import BasePermission


class HasPermissionKey(BasePermission):
    message = "You do not have permission to perform this action."

    def has_permission(self, request, view):
        key = getattr(view, "required_permission", None)
        if not key:
            return True
        user = request.user
        return bool(user and user.is_authenticated and user.has_permission_key(key))


class PermissionMapMixin:
    permission_map = {}
    required_permission = None
    write_permission = "system.configure"
    write_actions = {"create", "update", "partial_update", "destroy", "activate", "deactivate"}

    def get_permissions(self):
        mapped = self.permission_map.get(self.action)
        if mapped:
            self.required_permission = mapped
        elif self.action in self.write_actions:
            self.required_permission = self.write_permission
        return super().get_permissions()
