import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured


BASE_DIR = Path(__file__).resolve().parent.parent.parent


def env_bool(name, default=False):
    return os.environ.get(name, str(default)).lower() in {"1", "true", "yes", "on"}


def env_list(name, default=""):
    return [item.strip() for item in os.environ.get(name, default).split(",") if item.strip()]


SECRET_KEY = os.environ.get("SECRET_KEY", "dev-atestoaero-demo-change-me")
DEBUG = env_bool("DEBUG", True)
ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "localhost,127.0.0.1,0.0.0.0")
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS", "http://localhost:8000,http://127.0.0.1:8000")

if not DEBUG and SECRET_KEY.startswith("dev-atestoaero-demo"):
    raise ImproperlyConfigured("Configure SECRET_KEY antes de rodar com DEBUG=false.")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django_q",
    "atestoaero.core",
]

USE_S3 = env_bool("USE_S3", False)
if USE_S3:
    INSTALLED_APPS.append("storages")

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "atestoaero.config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "atestoaero" / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    }
]

WSGI_APPLICATION = "atestoaero.config.wsgi.application"

DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=600,
    )
}

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "atestoaero" / "static"]

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

if USE_S3:
    AWS_ACCESS_KEY_ID = os.environ.get("AWS_ACCESS_KEY_ID", "minioadmin")
    AWS_SECRET_ACCESS_KEY = os.environ.get("AWS_SECRET_ACCESS_KEY", "minioadmin")
    AWS_STORAGE_BUCKET_NAME = os.environ.get("AWS_STORAGE_BUCKET_NAME", "atestoaero")
    AWS_S3_ENDPOINT_URL = os.environ.get("AWS_S3_ENDPOINT_URL", "http://minio:9000")
    AWS_S3_REGION_NAME = os.environ.get("AWS_S3_REGION_NAME", "us-east-1")
    AWS_S3_ADDRESSING_STYLE = "path"
    AWS_QUERYSTRING_AUTH = env_bool("AWS_QUERYSTRING_AUTH", False)
    AWS_DEFAULT_ACL = None
    AWS_S3_FILE_OVERWRITE = False
    AWS_S3_OBJECT_PARAMETERS = {
        "CacheControl": "private, max-age=0",
    }
    AWS_S3_CUSTOM_DOMAIN = os.environ.get("AWS_S3_CUSTOM_DOMAIN", "localhost:9000/atestoaero")
    AWS_S3_URL_PROTOCOL = os.environ.get("AWS_S3_URL_PROTOCOL", "http:")
    STORAGES = {
        "default": {
            "BACKEND": "storages.backends.s3boto3.S3Boto3Storage",
        },
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
        },
    }

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

ATESTOAERO_PUBLIC_BASE_URL = os.environ.get("ATESTOAERO_PUBLIC_BASE_URL", "http://localhost:8000")
SIGNATURE_PROVIDER = os.environ.get("SIGNATURE_PROVIDER", "stub")
SIGNATURE_API_URL = os.environ.get("SIGNATURE_API_URL", "")
SIGNATURE_API_TOKEN = os.environ.get("SIGNATURE_API_TOKEN", "")
SIGNATURE_API_TIMEOUT = int(os.environ.get("SIGNATURE_API_TIMEOUT", "45"))
SIGNATURE_PADES_PROFILE = os.environ.get("SIGNATURE_PADES_PROFILE", "ICP-Brasil")
SIGNATURE_API_AUTH_HEADER = os.environ.get("SIGNATURE_API_AUTH_HEADER", "Authorization")
SIGNATURE_API_AUTH_PREFIX = os.environ.get("SIGNATURE_API_AUTH_PREFIX", "Bearer")
SIGNATURE_API_FILE_FIELD = os.environ.get("SIGNATURE_API_FILE_FIELD", "file")
SIGNATURE_API_EXTRA_FIELDS = os.environ.get("SIGNATURE_API_EXTRA_FIELDS", "{}")
DJI_DAT_DECODER_COMMAND = os.environ.get("DJI_DAT_DECODER_COMMAND", "")
DJI_DAT_DECODER_TIMEOUT = int(os.environ.get("DJI_DAT_DECODER_TIMEOUT", "120"))
Q_CLUSTER = {
    "name": "atestoaero",
    "workers": int(os.environ.get("Q_CLUSTER_WORKERS", "1")),
    "timeout": int(os.environ.get("Q_CLUSTER_TIMEOUT", "300")),
    "retry": int(os.environ.get("Q_CLUSTER_RETRY", "360")),
    "queue_limit": int(os.environ.get("Q_CLUSTER_QUEUE_LIMIT", "50")),
    "bulk": int(os.environ.get("Q_CLUSTER_BULK", "10")),
    "save_limit": int(os.environ.get("Q_CLUSTER_SAVE_LIMIT", "250")),
    "orm": "default",
}
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "dashboard"
LOGOUT_REDIRECT_URL = "login"

SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", False)
SESSION_COOKIE_SECURE = env_bool("SESSION_COOKIE_SECURE", False)
CSRF_COOKIE_SECURE = env_bool("CSRF_COOKIE_SECURE", False)
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
