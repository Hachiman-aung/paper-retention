import requests
from django.conf import settings


class EmailNotConfigured(Exception):
    pass


def graph_configured():
    return all(
        [
            settings.MICROSOFT_TENANT_ID,
            settings.MICROSOFT_CLIENT_ID,
            settings.MICROSOFT_CLIENT_SECRET,
            settings.MICROSOFT_SENDER_EMAIL,
        ]
    )


def _access_token():
    response = requests.post(
        f"https://login.microsoftonline.com/{settings.MICROSOFT_TENANT_ID}/oauth2/v2.0/token",
        data={
            "client_id": settings.MICROSOFT_CLIENT_ID,
            "client_secret": settings.MICROSOFT_CLIENT_SECRET,
            "scope": settings.MICROSOFT_GRAPH_SCOPE,
            "grant_type": "client_credentials",
        },
        timeout=15,
    )
    response.raise_for_status()
    return response.json()["access_token"]


def send_mail(*, recipient, subject, html_body):
    if not graph_configured():
        raise EmailNotConfigured("Microsoft Graph is not configured.")
    token = _access_token()
    response = requests.post(
        f"https://graph.microsoft.com/v1.0/users/{settings.MICROSOFT_SENDER_EMAIL}/sendMail",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={
            "message": {
                "subject": subject,
                "body": {"contentType": "HTML", "content": html_body},
                "toRecipients": [{"emailAddress": {"address": recipient}}],
            },
            "saveToSentItems": True,
        },
        timeout=20,
    )
    response.raise_for_status()
    return True
