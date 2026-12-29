import os

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.models import Role, User
from apps.departments.models import Department

DEV_USERS = [
    ("employee", "Employee", "IT", "employee"),
    ("depthead", "Department Head", "Finance", "department-head"),
    ("depthead-it", "Department Head", "IT", "department-head"),
    ("audit", "Audit", "Compliance", "audit-compliance"),
    ("finance", "Finance", "SPA", "finance-spa"),
    ("disposal", "Disposal", "Authority", "disposal-authority"),
    ("sysadmin", "System", "Administrator", "system-administrator"),
    ("superadmin", "Super", "Admin", "super-admin"),
]


class Command(BaseCommand):
    help = "Create local development accounts. Refuses to run outside DEBUG builds."

    def add_arguments(self, parser):
        parser.add_argument("--password", default=os.getenv("DEV_SEED_PASSWORD", "ChangeMe123!"))

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Development accounts can only be seeded with DEBUG enabled.")
        password = options["password"]
        created = 0
        for username, first_name, last_name, role_code in DEV_USERS:
            role = Role.objects.filter(code=role_code).first()
            if role is None:
                self.stderr.write(f"Missing role '{role_code}'. Run seed_master_data first.")
                continue
            department = None
            if role_code == "department-head":
                department_name = "IT" if username.endswith("-it") else "Finance"
                department = Department.objects.filter(name=department_name).first()
            elif role_code == "employee":
                department = Department.objects.filter(name="IT").first()
            user, was_created = User.objects.get_or_create(
                username=username,
                defaults={"first_name": first_name, "last_name": last_name},
            )
            user.first_name = first_name
            user.last_name = last_name
            user.email = f"{username}@example.local"
            user.role = role
            user.department = department
            user.is_staff = role_code in {"system-administrator", "super-admin"}
            user.is_superuser = role_code == "super-admin"
            user.set_password(password)
            user.save()
            created += int(was_created)
        self.stdout.write(
            self.style.SUCCESS(
                f"Development accounts ready ({created} created). Password source: DEV_SEED_PASSWORD or --password."
            )
        )
