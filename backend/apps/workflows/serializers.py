from rest_framework import serializers

from apps.workflows.models import WorkflowStep, WorkflowTemplate


class WorkflowStepSerializer(serializers.ModelSerializer):
    role_name = serializers.CharField(source="role.name", read_only=True)
    template_name = serializers.CharField(source="template.name", read_only=True)

    class Meta:
        model = WorkflowStep
        fields = [
            "id",
            "template",
            "template_name",
            "order",
            "name",
            "role",
            "role_name",
            "scope_to_department",
            "permission_key",
            "active",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        template = attrs.get("template", getattr(self.instance, "template", None))
        order = attrs.get("order", getattr(self.instance, "order", None))
        queryset = WorkflowStep.objects.filter(template=template, order=order)
        if self.instance:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError({"order": "This order is already used in the template."})
        return attrs


class WorkflowTemplateSerializer(serializers.ModelSerializer):
    main_type_name = serializers.CharField(source="main_type.name", read_only=True)
    step_count = serializers.IntegerField(source="steps.count", read_only=True)

    class Meta:
        model = WorkflowTemplate
        fields = [
            "id",
            "name",
            "description",
            "main_type",
            "main_type_name",
            "is_default",
            "active",
            "step_count",
            "created_at",
            "updated_at",
        ]
