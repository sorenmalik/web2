"""Settings for the portfolio API, staff dashboard and optional same-origin site."""
import os
import re
from datetime import timedelta
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.core.management.utils import get_random_secret_key

from .hosting import deployment_secret, managed_postgres

BASE_DIR = Path(__file__).resolve().parent.parent
STATE = BASE_DIR / "var"


def csv(name, default=""):
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


DEBUG = os.getenv("DJANGO_DEBUG") == "1"
SECRET_KEY = deployment_secret() or (get_random_secret_key() if DEBUG else "")
if not DEBUG and len(SECRET_KEY) < 50:
    raise ImproperlyConfigured("Set DJANGO_SECRET_KEY to a private random value of 50+ characters.")
ALLOWED_HOSTS = csv("ALLOWED_HOSTS", "127.0.0.1,localhost")
VERCEL = os.getenv("VERCEL") == "1"
for host in (os.getenv("VERCEL_URL"), os.getenv("VERCEL_PROJECT_PRODUCTION_URL")):
    if VERCEL and host:
        ALLOWED_HOSTS.append(host)
FRONTEND_URL = os.getenv("FRONTEND_URL", "/")
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
USE_TZ = True
TIME_ZONE = "UTC"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
FORMS_URLFIELD_ASSUME_HTTPS = True

INSTALLED_APPS = [
    "config.apps.PortfolioAdminConfig",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "axes",
    "corsheaders",
    "rest_framework",
    "portfolio",
    "contact",
]
MIDDLEWARE = [
    "config.middleware.RequestBoundary",
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",
]
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]

DATABASE_URL = os.getenv("DATABASE_URL", "")
POSTGRES_SCHEMA = os.getenv("POSTGRES_SCHEMA", "")
if POSTGRES_SCHEMA and (
    not re.fullmatch(r"[a-z][a-z0-9_]{0,62}", POSTGRES_SCHEMA)
    or POSTGRES_SCHEMA.startswith("pg_")
    or POSTGRES_SCHEMA in {"public", "auth", "storage", "information_schema"}
):
    raise ImproperlyConfigured("POSTGRES_SCHEMA must name a private application schema.")
if DATABASE_URL or os.getenv("POSTGRES_HOST"):
    connection_fields = managed_postgres(DATABASE_URL) if DATABASE_URL else {
        "NAME": os.getenv("POSTGRES_DB", "web2"),
        "USER": os.getenv("POSTGRES_USER", "web2"),
        "PASSWORD": os.environ["POSTGRES_PASSWORD"],
        "HOST": os.environ["POSTGRES_HOST"],
        "PORT": os.getenv("POSTGRES_PORT", "5432"),
    }
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.postgresql",
        **connection_fields,
        "OPTIONS": {"sslmode": os.getenv("POSTGRES_SSLMODE", "require" if DATABASE_URL else "prefer")},
        "CONN_MAX_AGE": 0 if VERCEL else 60,
        "CONN_HEALTH_CHECKS": True,
    }}
elif DEBUG:
    STATE.mkdir(exist_ok=True)
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.sqlite3", "NAME": STATE / "development.sqlite3",
    }}
else:
    raise ImproperlyConfigured("Set DATABASE_URL or POSTGRES_HOST. Enable DJANGO_DEBUG for local SQLite only.")

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/uploads/"
MEDIA_ROOT = STATE / "uploads"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
MEDIA_S3_ENDPOINT = os.getenv("MEDIA_S3_ENDPOINT")
MEDIA_DATABASE_STORAGE = os.getenv("MEDIA_DATABASE_STORAGE") == "1"
MEDIA_DATABASE_QUOTA = int(os.getenv("MEDIA_DATABASE_QUOTA", str(250 * 1024 * 1024)))
MEDIA_UPLOAD_LIMIT_MB = 3 if VERCEL else None
MEDIA_VIDEO_LIMIT_MB = 3 if VERCEL else (47 if MEDIA_S3_ENDPOINT or MEDIA_DATABASE_STORAGE else 100)
if MEDIA_DATABASE_STORAGE:
    STORAGES["default"] = {"BACKEND": "portfolio.storage.PortfolioDatabaseStorage"}
elif MEDIA_S3_ENDPOINT:
    from botocore.config import Config

    storage_options = {
        "endpoint_url": MEDIA_S3_ENDPOINT,
        "access_key": os.getenv("MEDIA_S3_ACCESS_KEY_ID"),
        "secret_key": os.getenv("MEDIA_S3_SECRET_ACCESS_KEY"),
        "region_name": os.getenv("MEDIA_S3_REGION"),
        "bucket_name": os.getenv("MEDIA_S3_BUCKET"),
    }
    if not all(storage_options.values()) or not MEDIA_S3_ENDPOINT.startswith("https://"):
        raise ImproperlyConfigured("Set the HTTPS endpoint and all private S3 media settings.")
    STORAGES["default"] = {
        "BACKEND": "portfolio.storage.PortfolioObjectStorage",
        "OPTIONS": {
            **storage_options,
            "file_overwrite": False,
            "default_acl": None,
            "client_config": Config(
                signature_version="s3v4",
                s3={"addressing_style": "path"},
                # Supabase supports S3 signatures without AWS's optional streaming checksums.
                request_checksum_calculation="when_required",
                response_checksum_validation="when_required",
            ),
        },
    }
FILE_UPLOAD_PERMISSIONS = 0o600
FILE_UPLOAD_DIRECTORY_PERMISSIONS = 0o700
FILE_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 1024 * 1024
DATA_UPLOAD_MAX_NUMBER_FILES = 4
WHITENOISE_ALLOW_ALL_ORIGINS = False
if os.getenv("SERVE_PORTFOLIO") == "1":
    WHITENOISE_ROOT = BASE_DIR.parent / "dist"
    WHITENOISE_INDEX_FILE = True

REST_FRAMEWORK = {
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAdminUser"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_AUTHENTICATION_CLASSES": [],
}
CORS_URLS_REGEX = r"^/api/"
CORS_ALLOWED_ORIGINS = csv("CORS_ORIGINS")
CORS_ALLOW_METHODS = ["GET", "POST", "OPTIONS"]
CORS_ALLOW_HEADERS = ["content-type", "accept"]
AUTHENTICATION_BACKENDS = ["axes.backends.AxesStandaloneBackend", "django.contrib.auth.backends.ModelBackend"]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation." + name}
    for name in ["UserAttributeSimilarityValidator", "MinimumLengthValidator",
                 "CommonPasswordValidator", "NumericPasswordValidator"]
]
AUTH_PASSWORD_VALIDATORS[1]["OPTIONS"] = {"min_length": 12}
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = timedelta(minutes=15)
AXES_LOCKOUT_PARAMETERS = ["ip_address"]
AXES_RESET_ON_SUCCESS = True
AXES_ENABLE_ADMIN = False
AXES_DISABLE_ACCESS_LOG = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Strict"
SESSION_COOKIE_AGE = 3600
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
TRUST_PROXY = os.getenv("TRUST_PROXY") == "1"
if TRUST_PROXY or VERCEL or os.getenv("SECURE_PROXY_HTTPS") == "1":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = os.getenv("HTTPS_ONLY") == "1"
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = SECURE_SSL_REDIRECT or os.getenv("SECURE_COOKIES") == "1"
CSRF_TRUSTED_ORIGINS = csv("CSRF_TRUSTED_ORIGINS")
if VERCEL:
    CSRF_TRUSTED_ORIGINS.extend(f"https://{host}" for host in ALLOWED_HOSTS if host.endswith(".vercel.app"))
SECURE_HSTS_SECONDS = 31536000 if SECURE_SSL_REDIRECT else 0
SECURE_REFERRER_POLICY = "same-origin"

CONTACT_NOTIFY_TO = os.getenv("CONTACT_NOTIFY_TO", "")
EMAIL_HOST = os.getenv("EMAIL_HOST", "")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = True
EMAIL_TIMEOUT = 5
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "")
if CONTACT_NOTIFY_TO and not (EMAIL_HOST and DEFAULT_FROM_EMAIL):
    raise ImproperlyConfigured("Set EMAIL_HOST and DEFAULT_FROM_EMAIL to enable notifications.")
