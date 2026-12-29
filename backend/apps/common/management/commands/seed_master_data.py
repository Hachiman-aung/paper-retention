from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from apps.accounts.constants import ROLE_SEED
from apps.accounts.models import Role
from apps.departments.models import Department
from apps.documents.models import Classification, DocumentSubtype, DocumentType
from apps.notifications.models import NotificationSetting
from apps.workflows.models import WorkflowStep, WorkflowTemplate

DEPARTMENTS = [
    ("IT", "it"),
    ("HR", "hr"),
    ("Finance", "finance"),
    ("Ecommerce", "ecommerce"),
    ("Supply Chain", "supply-chain"),
    ("Marketing", "marketing"),
    ("Operation", "operation"),
    ("Facility", "facility"),
    ("Merchandizing", "merchandizing"),
    ("MCS", "mcs"),
]

CLASSIFICATIONS = [
    ("Highly Confidential", "highly-confidential", "critical", "Only selected and designated persons", True),
    ("Confidential", "confidential", "high", "Session, department, or selected group", False),
    ("Internal Use", "internal-use", "medium", "All employees", False),
    ("Public", "public", "low", "Employees and public", False),
]

DOCUMENT_TYPES = [
    ("Financial Information", "financial-information", False),
    ("Company Information", "company-information", False),
    ("HR", "hr", False),
    ("IT", "it", False),
    ("Other", "other", True),
]

SUBTYPES = {
    "financial-information": [
        ("Accounting & financial records", {"suggested_retention_years": 7}),
        ("Financial statements & supporting schedules", {}),
        ("Tax records, invoices & supporting documents", {}),
        ("Procurement & supplier records", {}),
        ("Inventory records", {}),
        ("Bank/payment supporting documents", {}),
    ],
    "company-information": [
        ("Contracts & agreements", {"suggested_retention_base": "contract period", "suggested_retention_years": 7}),
        ("Board minutes & governance records", {}),
        ("Legal documents / litigation records", {}),
        ("Routine operational documents", {}),
        ("Routine operational documents - copies", {}),
        ("Internal audit reports & working papers", {}),
        ("Temporary administrative records", {}),
    ],
    "hr": [
        ("CV / Resume - unsuccessful applicants", {}),
        ("Employment contracts", {}),
        ("Payroll / salary records", {}),
        ("Selected candidate CV", {}),
        ("Tax-related employee records", {}),
    ],
    "it": [
        ("Business-critical email", {}),
        ("IT logs & security event logs", {}),
        ("CCTV / physical security footage", {}),
        ("Source code, system configuration & application backups", {}),
        ("Customer/CRM master data & transaction history", {}),
    ],
}

WORKFLOW_STEPS = [
    (1, "Department Head Review", "department-head", True),
    (2, "Audit & Compliance Review", "audit-compliance", False),
    (3, "Finance-SPA Review", "finance-spa", False),
]


class Command(BaseCommand):
    help = "Idempotently seed master data (roles, departments, types, subtypes, classifications, workflow)."

    @transaction.atomic
    def handle(self, *args, **options):
        for role in ROLE_SEED:
            Role.objects.get_or_create(
                code=role["code"],
                defaults={
                    "name": role["name"],
                    "description": role["description"],
                    "permissions": role["permissions"],
                },
            )

        for name, code in DEPARTMENTS:
            Department.objects.get_or_create(code=code, defaults={"name": name})

        for name, code, sensitivity, visibility, requires_users in CLASSIFICATIONS:
            Classification.objects.get_or_create(
                code=code,
                defaults={
                    "name": name,
                    "sensitivity": sensitivity,
                    "visibility": visibility,
                    "requires_authorized_users": requires_users,
                },
            )

        for name, code, allows_free_text in DOCUMENT_TYPES:
            DocumentType.objects.get_or_create(
                code=code, defaults={"name": name, "allows_free_text": allows_free_text}
            )

        for type_code, subtypes in SUBTYPES.items():
            main_type = DocumentType.objects.filter(code=type_code).first()
            if main_type is None:
                continue
            for name, retention in subtypes:
                DocumentSubtype.objects.get_or_create(
                    code=f"{type_code}-{slugify(name)}"[:120],
                    defaults={"main_type": main_type, "name": name, **retention},
                )

        template, _ = WorkflowTemplate.objects.get_or_create(
            name="Standard Records Approval",
            defaults={
                "description": "Department Head, Audit & Compliance, then Finance-SPA.",
                "is_default": True,
            },
        )
        for order, name, role_code, scope in WORKFLOW_STEPS:
            role = Role.objects.filter(code=role_code).first()
            if role is None:
                continue
            WorkflowStep.objects.get_or_create(
                template=template,
                order=order,
                defaults={"name": name, "role": role, "scope_to_department": scope},
            )

        NotificationSetting.load()
        self.stdout.write(self.style.SUCCESS("Master data seed complete."))
