from django.conf import settings
from django.db.models import Q
from django_auth_ldap.backend import LDAPBackend


class DocuFlowLDAPBackend(LDAPBackend):
    def get_or_create_user(self, username, ldap_user):
        user = super().get_or_create_user(username, ldap_user)
        if user is not None:
            self.sync_from_directory(user, ldap_user)
        return user

    def sync_from_directory(self, user, ldap_user):
        from apps.accounts.models import ADGroupMapping
        from apps.departments.models import Department

        groups = set()
        for attribute in ("group_names", "group_dns"):
            try:
                groups.update(getattr(ldap_user, attribute) or [])
            except Exception:
                continue

        mappings = list(
            ADGroupMapping.objects.filter(active=True, group_name__in=groups).select_related(
                "role", "department"
            )
        )
        role = next((mapping.role for mapping in mappings if mapping.role_id), None)
        department = next((mapping.department for mapping in mappings if mapping.department_id), None)

        if department is None and settings.LDAP_DEPARTMENT_ATTR:
            raw_value = (ldap_user.attrs or {}).get(settings.LDAP_DEPARTMENT_ATTR)
            if isinstance(raw_value, (list, tuple)):
                raw_value = raw_value[0] if raw_value else ""
            if raw_value:
                department = Department.objects.filter(
                    Q(name__iexact=str(raw_value)) | Q(code__iexact=str(raw_value))
                ).first()

        changed_fields = []
        if role is not None and user.role_id != role.id:
            user.role = role
            changed_fields.append("role")
        if department is not None and user.department_id != department.id:
            user.department = department
            changed_fields.append("department")
        if ldap_user.dn and user.external_id != ldap_user.dn:
            user.external_id = ldap_user.dn
            changed_fields.append("external_id")
        if changed_fields:
            user.save(update_fields=changed_fields)
