from rest_framework import serializers

from apps.accounts.models import ADGroupMapping, Role, User
from apps.departments.models import Department
from apps.departments.serializers import DepartmentSummarySerializer


class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ["id", "name", "code", "description", "permissions", "active", "created_at", "updated_at"]


class RoleSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ["id", "name", "code"]


class UserSummarySerializer(serializers.ModelSerializer):
    display_name = serializers.CharField(read_only=True)
    role_name = serializers.CharField(source="role.name", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "display_name",
            "email",
            "role_name",
            "department_name",
            "is_active",
        ]


class MeSerializer(serializers.ModelSerializer):
    display_name = serializers.CharField(read_only=True)
    full_name = serializers.CharField(source="get_full_name", read_only=True)
    role = RoleSummarySerializer(read_only=True)
    department = DepartmentSummarySerializer(read_only=True)
    permissions = serializers.SerializerMethodField()
    is_system_admin = serializers.BooleanField(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "display_name",
            "role",
            "department",
            "permissions",
            "is_system_admin",
            "is_superuser",
            "mute_noncritical_reminders",
            "is_break_glass",
        ]

    def get_permissions(self, obj):
        return sorted(obj.permission_keys())


class AdminUserSerializer(serializers.ModelSerializer):
    role = serializers.PrimaryKeyRelatedField(queryset=Role.objects.all(), allow_null=True, required=False)
    department = serializers.PrimaryKeyRelatedField(
        queryset=Department.objects.all(), allow_null=True, required=False
    )
    role_name = serializers.CharField(source="role.name", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)
    display_name = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "display_name",
            "role",
            "role_name",
            "department",
            "department_name",
            "is_active",
            "is_break_glass",
            "external_id",
            "mute_noncritical_reminders",
            "last_login",
            "date_joined",
        ]
        read_only_fields = ["username", "email", "first_name", "last_name", "external_id", "last_login", "date_joined"]


class PreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["mute_noncritical_reminders"]


class ADGroupMappingSerializer(serializers.ModelSerializer):
    role_name = serializers.CharField(source="role.name", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)

    class Meta:
        model = ADGroupMapping
        fields = [
            "id",
            "group_name",
            "role",
            "role_name",
            "department",
            "department_name",
            "active",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        role = attrs.get("role", getattr(self.instance, "role", None))
        department = attrs.get("department", getattr(self.instance, "department", None))
        active = attrs.get("active", getattr(self.instance, "active", True))
        if active and not role and not department:
            raise serializers.ValidationError("Map the AD group to at least one role or department.")
        return attrs
