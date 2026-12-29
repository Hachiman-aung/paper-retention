import pytest
from django.core.management import call_command
from rest_framework.test import APIClient

from apps.accounts.models import Role, User
from apps.departments.models import Department
from apps.documents.models import Classification, DocumentSubtype, DocumentType


@pytest.fixture
def seeded(db):
    call_command("seed_master_data", verbosity=0)


def make_user(username, role_code, department_code=None, password="TestPass!2345", **extra):
    role = Role.objects.get(code=role_code)
    department = Department.objects.get(code=department_code) if department_code else None
    return User.objects.create_user(
        username=username,
        password=password,
        email=f"{username}@example.local",
        role=role,
        department=department,
        **extra,
    )


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def users(seeded):
    return {
        "employee": make_user("employee1", "employee", "it"),
        "employee_other": make_user("employee2", "employee", "hr"),
        "dept_head": make_user("depthead1", "department-head", "it"),
        "dept_head_hr": make_user("depthead2", "department-head", "hr"),
        "audit": make_user("audit1", "audit-compliance"),
        "finance": make_user("finance1", "finance-spa"),
        "disposal": make_user("disposal1", "disposal-authority"),
        "admin": make_user("admin1", "system-administrator"),
    }


@pytest.fixture
def document_data(seeded, users):
    main_type = DocumentType.objects.get(code="financial-information")
    subtype = DocumentSubtype.objects.get(code__startswith="financial-information-accounting")
    classification = Classification.objects.get(code="internal-use")
    return {
        "title": "Annual procurement assessment FY25",
        "description": "Supporting assessment",
        "department": users["employee"].department_id,
        "main_type": main_type.id,
        "subtype": subtype.id,
        "classification": classification.id,
        "record_start_date": "2025-01-01",
        "record_end_date": "2025-12-31",
        "calendar_date": "2026-01-05",
    }
