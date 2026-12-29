from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models

from apps.accounts.constants import ALL_PERMISSION_KEYS


class Role(models.Model):
    name = models.CharField(max_length=100, unique=True)
    code = models.SlugField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    permissions = models.JSONField(default=list, blank=True)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def permission_set(self):
        return {key for key in self.permissions or [] if key in ALL_PERMISSION_KEYS}


class User(AbstractUser):
    role = models.ForeignKey(Role, null=True, blank=True, on_delete=models.SET_NULL, related_name="users")
    department = models.ForeignKey(
        "departments.Department", null=True, blank=True, on_delete=models.SET_NULL, related_name="users"
    )
    external_id = models.CharField(max_length=255, blank=True)
    is_break_glass = models.BooleanField(default=False)
    mute_noncritical_reminders = models.BooleanField(default=False)

    @property
    def display_name(self):
        return self.get_full_name() or self.username

    def permission_keys(self):
        if self.is_superuser:
            return set(ALL_PERMISSION_KEYS)
        return self.role.permission_set() if self.role else set()

    def has_permission_key(self, key):
        return key in self.permission_keys()

    @property
    def is_system_admin(self):
        return self.is_superuser or self.has_permission_key("system.configure")


class ADGroupMapping(models.Model):
    group_name = models.CharField(
        max_length=255,
        unique=True,
        help_text="AD group CN or distinguished name as returned by LDAP.",
    )
    role = models.ForeignKey(Role, null=True, blank=True, on_delete=models.SET_NULL, related_name="group_mappings")
    department = models.ForeignKey(
        "departments.Department", null=True, blank=True, on_delete=models.SET_NULL, related_name="group_mappings"
    )
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["group_name"]

    def __str__(self):
        return self.group_name

    def clean(self):
        if not self.active:
            return
        if not self.role and not self.department:
            raise ValidationError("Map the AD group to at least one role or department.")
