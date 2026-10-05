import ipaddress
import os
from pathlib import Path
from urllib.parse import urlparse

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
    AWS_QUERYSTRING_AUTH = env_bool("AWS_QUERYSTRING_AUTH", True)
    AWS_DEFAULT_ACL = None
    AWS_S3_FILE_OVERWRITE = False
    AWS_S3_OBJECT_PARAMETERS = {
        "CacheControl": "private, max-age=0",
    }
    AWS_S3_CUSTOM_DOMAIN = os.environ.get("AWS_S3_CUSTOM_DOMAIN") or None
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
PUBLIC_LINK_TTL_DAYS = int(os.environ.get("PUBLIC_LINK_TTL_DAYS", "90"))
SIGNATURE_PROVIDER = os.environ.get("SIGNATURE_PROVIDER", "stub")
SIGNATURE_API_URL = os.environ.get("SIGNATURE_API_URL", "")
SIGNATURE_API_TOKEN = os.environ.get("SIGNATURE_API_TOKEN", "")
SIGNATURE_API_TIMEOUT = int(os.environ.get("SIGNATURE_API_TIMEOUT", "45"))
SIGNATURE_KMS_API_BASE_URL = os.environ.get("SIGNATURE_KMS_API_BASE_URL", "https://kms.bry.com.br/kms/rest/v1")
SIGNATURE_KMS_PIN = os.environ.get("SIGNATURE_KMS_PIN", "")
SIGNATURE_KMS_PIN_BASE64 = os.environ.get("SIGNATURE_KMS_PIN_BASE64", "")
SIGNATURE_KMS_TOKEN = os.environ.get("SIGNATURE_KMS_TOKEN", "")
SIGNATURE_KMS_CERTIFICATE_UUID = os.environ.get("SIGNATURE_KMS_CERTIFICATE_UUID", "")
SIGNATURE_KMS_CERTIFICATE_UUID_FIELD = os.environ.get("SIGNATURE_KMS_CERTIFICATE_UUID_FIELD", "uuid_certificado")
SIGNATURE_AUTH_MODE = os.environ.get("SIGNATURE_AUTH_MODE", "bearer_token")
SIGNATURE_OAUTH_TOKEN_URL = os.environ.get("SIGNATURE_OAUTH_TOKEN_URL", "")
SIGNATURE_OAUTH_CLIENT_ID = os.environ.get("SIGNATURE_OAUTH_CLIENT_ID", "")
SIGNATURE_OAUTH_CLIENT_SECRET = os.environ.get("SIGNATURE_OAUTH_CLIENT_SECRET", "")
SIGNATURE_OAUTH_SCOPE = os.environ.get("SIGNATURE_OAUTH_SCOPE", "")
SIGNATURE_OAUTH_AUDIENCE = os.environ.get("SIGNATURE_OAUTH_AUDIENCE", "")
SIGNATURE_OAUTH_AUTH_METHOD = os.environ.get("SIGNATURE_OAUTH_AUTH_METHOD", "basic")
SIGNATURE_OAUTH_EXTRA_FIELDS = os.environ.get("SIGNATURE_OAUTH_EXTRA_FIELDS", "{}")
SIGNATURE_PADES_PROFILE = os.environ.get("SIGNATURE_PADES_PROFILE", "ADRB")
SIGNATURE_API_AUTH_HEADER = os.environ.get("SIGNATURE_API_AUTH_HEADER", "Authorization")
SIGNATURE_API_AUTH_PREFIX = os.environ.get("SIGNATURE_API_AUTH_PREFIX", "Bearer")
SIGNATURE_API_EXTRA_HEADERS = os.environ.get("SIGNATURE_API_EXTRA_HEADERS", "{}")
SIGNATURE_API_FILE_FIELD = os.environ.get("SIGNATURE_API_FILE_FIELD", "file")
SIGNATURE_API_REQUEST_MODE = os.environ.get("SIGNATURE_API_REQUEST_MODE", "multipart")
SIGNATURE_API_JSON_ROOT_FIELD = os.environ.get("SIGNATURE_API_JSON_ROOT_FIELD", "")
SIGNATURE_API_PDF_BASE64_FIELD = os.environ.get("SIGNATURE_API_PDF_BASE64_FIELD", "pdf_base64")
SIGNATURE_API_FILENAME_FIELD = os.environ.get("SIGNATURE_API_FILENAME_FIELD", "filename")
SIGNATURE_API_PAYLOAD_TEMPLATE = os.environ.get("SIGNATURE_API_PAYLOAD_TEMPLATE", "")
SIGNATURE_API_RESPONSE_PDF_FIELDS = env_list(
    "SIGNATURE_API_RESPONSE_PDF_FIELDS",
    "signed_pdf_base64,signedPdfBase64,pdf_base64,document,signedDocument,data.document,data.signedPdfBase64",
)
SIGNATURE_API_RESPONSE_PROTOCOL_FIELDS = env_list(
    "SIGNATURE_API_RESPONSE_PROTOCOL_FIELDS",
    "protocol,signature_protocol,transaction_id,signature_id,id,data.protocol,data.id",
)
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

SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", not DEBUG)
SESSION_COOKIE_SECURE = env_bool("SESSION_COOKIE_SECURE", not DEBUG)
CSRF_COOKIE_SECURE = env_bool("CSRF_COOKIE_SECURE", not DEBUG)
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_HSTS_SECONDS = int(os.environ.get("SECURE_HSTS_SECONDS", "0" if DEBUG else "31536000"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = env_bool("SECURE_HSTS_INCLUDE_SUBDOMAINS", False)
SECURE_HSTS_PRELOAD = env_bool("SECURE_HSTS_PRELOAD", False)
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
X_FRAME_OPTIONS = "DENY"

public_url = urlparse(ATESTOAERO_PUBLIC_BASE_URL)
public_host = (public_url.hostname or "").lower()
local_hosts = {"", "localhost", "127.0.0.1", "0.0.0.0", "::1", "testserver"}


def is_local_or_private_host(host):
    candidate = (host or "").strip().strip("[]").lstrip(".").lower()
    if candidate in local_hosts or candidate.endswith(".localhost"):
        return True
    if candidate == "*":
        return False
    try:
        address = ipaddress.ip_address(candidate)
    except ValueError:
        return False
    return address.is_private or address.is_loopback


public_allowed_hosts = [host for host in ALLOWED_HOSTS if not is_local_or_private_host(host)]
is_public_deployment = not is_local_or_private_host(public_host) or bool(public_allowed_hosts)

if is_public_deployment and DEBUG:
    raise ImproperlyConfigured("DEBUG=true não pode ser usado com ATESTOAERO_PUBLIC_BASE_URL pública.")
if DEBUG and public_allowed_hosts:
    raise ImproperlyConfigured("DEBUG=true não pode ser usado com domínios públicos em ALLOWED_HOSTS.")
if is_public_deployment and public_url.scheme != "https":
    raise ImproperlyConfigured("ATESTOAERO_PUBLIC_BASE_URL pública deve usar HTTPS.")
if is_public_deployment and (not SESSION_COOKIE_SECURE or not CSRF_COOKIE_SECURE):
    raise ImproperlyConfigured("Cookies Secure são obrigatórios em uma implantação pública.")
if not DEBUG and (len(SECRET_KEY) < 50 or SECRET_KEY.startswith("dev-atestoaero-demo")):
    raise ImproperlyConfigured("Configure uma SECRET_KEY aleatória com pelo menos 50 caracteres.")
