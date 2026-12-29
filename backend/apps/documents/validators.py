import hashlib
import mimetypes
import os
import socket

from django.conf import settings
from rest_framework.exceptions import ValidationError

EXTENSION_MIME_TYPES = {
    "pdf": {"application/pdf"},
    "doc": {"application/msword"},
    "docx": {"application/vnd.openxmlformats-officedocument.wordprocessingml.document"},
    "xls": {"application/vnd.ms-excel"},
    "xlsx": {"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"},
    "ppt": {"application/vnd.ms-powerpoint"},
    "pptx": {"application/vnd.openxmlformats-officedocument.presentationml.presentation"},
    "txt": {"text/plain"},
    "csv": {"text/csv", "application/csv", "text/plain"},
    "eml": {"message/rfc822"},
    "msg": {"application/vnd.ms-outlook", "application/octet-stream"},
    "png": {"image/png"},
    "jpg": {"image/jpeg"},
    "jpeg": {"image/jpeg"},
    "gif": {"image/gif"},
    "zip": {"application/zip", "application/x-zip-compressed"},
}


def validate_upload(file):
    name = os.path.basename(file.name)
    extension = os.path.splitext(name)[1].lstrip(".").lower()
    if extension not in settings.ALLOWED_UPLOAD_EXTENSIONS:
        raise ValidationError(
            {"file": f"File extension '.{extension}' is not allowed."}
        )
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    if file.size > max_bytes:
        raise ValidationError({"file": f"File exceeds the {settings.MAX_UPLOAD_MB} MB limit."})

    declared = (getattr(file, "content_type", "") or "").lower()
    guessed, _ = mimetypes.guess_type(name)
    allowed_mimes = EXTENSION_MIME_TYPES.get(extension, set())
    if guessed:
        allowed_mimes = allowed_mimes | {guessed.lower()}
    if declared and declared != "application/octet-stream" and declared not in allowed_mimes:
        raise ValidationError({"file": "The declared MIME type does not match the file extension."})
    return name, extension


def checksum_sha256(file):
    digest = hashlib.sha256()
    position = file.tell() if hasattr(file, "tell") else 0
    for chunk in file.chunks():
        digest.update(chunk)
    if hasattr(file, "seek"):
        file.seek(position)
    return digest.hexdigest()


def scan_file(file):
    if not settings.CLAMAV_HOST:
        return "skipped"
    position = file.tell() if hasattr(file, "tell") else 0
    try:
        with socket.create_connection((settings.CLAMAV_HOST, settings.CLAMAV_PORT), timeout=10) as sock:
            sock.sendall(b"zINSTREAM\0")
            for chunk in file.chunks():
                sock.sendall(len(chunk).to_bytes(4, "big") + chunk)
            sock.sendall((0).to_bytes(4, "big"))
            response = sock.recv(4096).decode("utf-8", errors="ignore")
        if "FOUND" in response:
            return "infected"
        if "OK" in response:
            return "clean"
        return "pending"
    except OSError:
        return "pending"
    finally:
        if hasattr(file, "seek"):
            file.seek(position)
