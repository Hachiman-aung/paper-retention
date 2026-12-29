from .base import *  # noqa: F401,F403

DEBUG = env_bool("DEBUG", True)  # noqa: F405
ALLOWED_HOSTS = ["*"]
CORS_ALLOW_ALL_ORIGINS = True

if "django.contrib.auth.backends.ModelBackend" not in AUTHENTICATION_BACKENDS:  # noqa: F405
    AUTHENTICATION_BACKENDS.append("django.contrib.auth.backends.ModelBackend")  # noqa: F405

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
