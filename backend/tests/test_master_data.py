import pytest
from django.core.management import call_command
from django.core.exceptions import ValidationError

from apps.accounts.models import ADGroupMapping, Role
from apps.audit_logs.models import AuditLog
from apps.departments.models import Department
from apps.documents.models import DocumentSubtype, DocumentType

pytestmark = pytest.mark.django_db


def test_seed_is_idempotent_and_uses_known_retention(seeded):
    counts = (
        Role.objects.count(),
        Department.objects.count(),
        DocumentType.objects.count(),
        DocumentSubtype.objects.count(),
    )
    call_command("seed_master_data", verbosity=0)
    assert counts == (
        Role.objects.count(),
        Department.objects.count(),
        DocumentType.objects.count(),
        DocumentSubtype.objects.count(),
    )
    accounting = DocumentSubtype.objects.get(code="financial-information-accounting-financial-records")
    contracts = DocumentSubtype.objects.get(code="company-information-contracts-agreements")
    blank = DocumentSubtype.objects.get(
        code="financial-information-financial-statements-supporting-schedules"
    )
    assert accounting.suggested_retention_years == 7
    assert contracts.suggested_retention_base == "contract period"
    assert contracts.suggested_retention_years == 7
    assert blank.suggested_retention_years is None
    assert ADGroupMapping.objects.count() == 0


def test_deactivation_keeps_historical_records(client, users, document_data):
    client.force_authenticate(users["employee"])
    document = client.post("/api/documents/", document_data, format="json").json()
    department = users["employee"].department

    client.force_authenticate(users["admin"])
    response = client.delete(f"/api/departments/{department.id}/")
    assert response.status_code == 204
    department.refresh_from_db()
    assert department.active is False

    client.force_authenticate(users["employee"])
    detail = client.get(f"/api/documents/{document['id']}/").json()
    assert detail["department"]["name"] == department.name
    new_form = client.get("/api/departments/?active=1").json()
    assert all(item["id"] != department.id for item in new_form["results"])

    client.force_authenticate(users["admin"])
    created = client.post(
        "/api/departments/",
        {"name": "Temporary", "code": "temporary"},
        format="json",
    )
    assert created.status_code == 201
    deleted = client.delete(f"/api/departments/{created.json()['id']}/")
    assert deleted.status_code == 204
    assert not Department.objects.filter(code="temporary").exists()


def test_rename_type_reflects_without_deploy(client, users, document_data):
    client.force_authenticate(users["employee"])
    document = client.post("/api/documents/", document_data, format="json").json()
    client.force_authenticate(users["admin"])
    main_type = DocumentType.objects.get(id=document_data["main_type"])
    response = client.patch(
        f"/api/document-types/{main_type.id}/", {"name": "Finance Records"}, format="json"
    )
    assert response.status_code == 200
    client.force_authenticate(users["employee"])
    detail = client.get(f"/api/documents/{document['id']}/").json()
    assert detail["main_type_name"] == "Finance Records"


def test_audit_entries_are_append_only(users):
    entry = AuditLog.objects.create(action="test.event")
    entry.action = "tampered"
    with pytest.raises(ValidationError):
        entry.save()
    with pytest.raises(ValidationError):
        entry.delete()
