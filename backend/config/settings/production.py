import os

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F401,F403

DEBUG = False

if SECRET_KEY == "dev-insecure-secret-key-change-me":  # noqa: F405
    raise ImproperlyConfigured("Set DJANGO_SECRET_KEY to a strong random value in production.")

if not env_list("ALLOWED_HOSTS"):  # noqa: F405
    raise ImproperlyConfigured("Set ALLOWED_HOSTS in production.")

if not LDAP_ENABLED:  # noqa: F405
    raise ImproperlyConfigured("LDAP_ENABLED must be true in production; local passwords are not allowed.")

AUTHENTICATION_BACKENDS = ["apps.accounts.ldap_backend.DocuFlowLDAPBackend"]
if env_bool("LOCAL_BREAK_GLASS_ENABLED", False):  # noqa: F405
    AUTHENTICATION_BACKENDS.append("django.contrib.auth.backends.ModelBackend")

SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", True)  # noqa: F405
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", "31536000"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOWED_ORIGINS = env_list("CORS_ALLOWED_ORIGINS", "")  # noqa: F405
if not CORS_ALLOWED_ORIGINS:
    raise ImproperlyConfigured("Set CORS_ALLOWED_ORIGINS in production.")

if SENTRY_DSN:  # noqa: F405
    import sentry_sdk
    from sentry_sdk.integrations.celery import CeleryIntegration
    from sentry_sdk.integrations.django import DjangoIntegration

    sentry_sdk.init(
        dsn=SENTRY_DSN,  # noqa: F405
        environment=SENTRY_ENVIRONMENT,  # noqa: F405
        integrations=[DjangoIntegration(), CeleryIntegration()],
        traces_sample_rate=float(os.getenv("SENTRY_TRACES_SAMPLE_RATE", "0.0")),
        send_default_pii=False,
    )
