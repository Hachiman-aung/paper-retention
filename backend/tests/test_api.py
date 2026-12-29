import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from apps.audit_logs.models import AuditLog


pytestmark = pytest.mark.django_db


def test_endpoints_require_authentication(client):
    for url in ["/api/documents/", "/api/departments/", "/api/audit/", "/api/notifications/"]:
        response = client.get(url)
        assert response.status_code in (401, 403), url


def test_login_and_me_permissions(client, users):
    response = client.post(
        "/api/token/", {"username": "employee1", "password": "TestPass!2345"}, format="json"
    )
    assert response.status_code == 200
    tokens = response.json()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
    me = client.get("/api/auth/me/")
    assert me.status_code == 200
    data = me.json()
    assert data["role"]["code"] == "employee"
    assert data["department"]["code"] == "it"
    assert "document.create" in data["permissions"]
    refresh = client.post("/api/token/refresh/", {"refresh": tokens["refresh"]}, format="json")
    assert refresh.status_code == 200


def test_employee_cannot_use_admin_or_audit_endpoints(client, users):
    client.force_authenticate(users["employee"])
    response = client.post(
        "/api/classifications/",
        {"name": "Secret", "code": "secret", "sensitivity": "high", "visibility": "Members"},
        format="json",
    )
    assert response.status_code == 403
    assert client.get("/api/audit/").status_code == 403
    assert client.get("/api/ad-group-mappings/").status_code == 403


def test_registration_persists_and_enforces_visibility(client, users, document_data):
    client.force_authenticate(users["employee"])
    response = client.post("/api/documents/", document_data, format="json")
    assert response.status_code == 201, response.content
    body = response.json()
    assert body["reference_number"].startswith("DOC-")
    assert body["status"] == "draft"
    assert body["suggested_retention_years"] == 7
    assert "7 years" in body["suggested_retention_display"]
    document_id = body["id"]

    again = client.get("/api/documents/")
    assert again.json()["count"] == 1

    client.force_authenticate(users["employee_other"])
    assert client.get(f"/api/documents/{document_id}/").status_code == 404

    client.force_authenticate(users["dept_head"])
    assert client.get(f"/api/documents/{document_id}/").status_code == 200

    client.force_authenticate(users["audit"])
    assert client.get(f"/api/documents/{document_id}/").status_code == 200


def test_other_type_requires_free_text(client, users):
    from apps.documents.models import Classification, DocumentType

    client.force_authenticate(users["employee"])
    response = client.post(
        "/api/documents/",
        {
            "title": "Misc record",
            "department": users["employee"].department_id,
            "main_type": DocumentType.objects.get(code="other").id,
            "classification": Classification.objects.get(code="internal-use").id,
        },
        format="json",
    )
    assert response.status_code == 400
    assert "other_description" in response.json()


def test_file_upload_checksum_and_download_audit(client, users, document_data, tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    client.force_authenticate(users["employee"])
    document = client.post("/api/documents/", document_data, format="json").json()
    upload = SimpleUploadedFile("evidence.pdf", b"%PDF-1.4 test content", content_type="application/pdf")
    response = client.post(
        f"/api/documents/{document['id']}/upload-file/", {"file": upload}, format="multipart"
    )
    assert response.status_code == 201, response.content
    body = response.json()
    assert len(body["checksum_sha256"]) == 64
    assert body["scan_status"] == "skipped"
    download = client.get(f"/api/documents/{document['id']}/download/?file={body['id']}")
    assert download.status_code == 200
    assert download.json()["name"] == "evidence.pdf"
    assert AuditLog.objects.filter(action="document.downloaded").exists()


def test_invalid_file_extension_rejected(client, users, document_data):
    client.force_authenticate(users["employee"])
    document = client.post("/api/documents/", document_data, format="json").json()
    upload = SimpleUploadedFile("script.exe", b"binary", content_type="application/octet-stream")
    response = client.post(
        f"/api/documents/{document['id']}/upload-file/", {"file": upload}, format="multipart"
    )
    assert response.status_code == 400
