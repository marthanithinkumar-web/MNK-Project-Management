import json
import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = os.getenv("PMS_DEBUG", "") == "1"
SECRET_KEY = os.getenv("PMS_SECRET_KEY") or ("local-development-only" if DEBUG else "")
if not SECRET_KEY or (not DEBUG and len(SECRET_KEY) < 50):
    raise ImproperlyConfigured("Set a strong PMS_SECRET_KEY of at least 50 characters.")

ALLOWED_HOSTS = os.getenv("PMS_ALLOWED_HOSTS", "localhost,127.0.0.1" if DEBUG else "").split(",")
if not DEBUG and any(host in {"", "*"} for host in ALLOWED_HOSTS):
    raise ImproperlyConfigured("Set explicit PMS_ALLOWED_HOSTS.")

INSTALLED_APPS = [
    "django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",
    "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles",
    "portfolio",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "pms.urls"
WSGI_APPLICATION = "pms.wsgi.application"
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
if DEBUG and not os.getenv("PMS_DB_NAME"):
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "pms.sqlite3"}}
else:
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ["PMS_DB_NAME"],
        "USER": os.environ["PMS_DB_USER"],
        "PASSWORD": os.environ["PMS_DB_PASSWORD"],
        "HOST": os.environ["PMS_DB_HOST"],
        "PORT": os.getenv("PMS_DB_PORT", "5432"),
        "OPTIONS": {"sslmode": os.getenv("PMS_DB_SSLMODE", "verify-full")},
    }}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{name}"}
    for name in ("UserAttributeSimilarityValidator", "MinimumLengthValidator",
                 "CommonPasswordValidator", "NumericPasswordValidator")
]
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/accounts/login/"
LANGUAGE_CODE = "en"
TIME_ZONE = "UTC"
USE_TZ = True
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
SECURE_SSL_REDIRECT = not DEBUG
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_HSTS_SECONDS = 31536000 if not DEBUG else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG and os.getenv("PMS_HSTS_INCLUDE_SUBDOMAINS") == "1"
SECURE_HSTS_PRELOAD = SECURE_HSTS_INCLUDE_SUBDOMAINS and os.getenv("PMS_HSTS_PRELOAD") == "1"
if os.getenv("PMS_TRUST_TLS_PROXY") == "1":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

PMS_GITHUB_REPOSITORIES = json.loads(os.getenv("PMS_GITHUB_REPOSITORIES", "{}"))
if not isinstance(PMS_GITHUB_REPOSITORIES, dict):
    raise ImproperlyConfigured("PMS_GITHUB_REPOSITORIES must be a JSON object.")

PMS_GITHUB_APP_CLIENT_ID = os.getenv("PMS_GITHUB_APP_CLIENT_ID", "")
PMS_GITHUB_APP_PRIVATE_KEY = os.getenv("PMS_GITHUB_APP_PRIVATE_KEY", "")

PMS_DEPLOYMENT_PROVIDERS = json.loads(os.getenv("PMS_DEPLOYMENT_PROVIDERS", "{}"))
if not isinstance(PMS_DEPLOYMENT_PROVIDERS, dict):
    raise ImproperlyConfigured("PMS_DEPLOYMENT_PROVIDERS must be a JSON object.")

PMS_DATABASE_PROVIDERS = json.loads(os.getenv("PMS_DATABASE_PROVIDERS", "{}"))
if not isinstance(PMS_DATABASE_PROVIDERS, dict):
    raise ImproperlyConfigured("PMS_DATABASE_PROVIDERS must be a JSON object.")

PMS_OPENAI_API_KEY = os.getenv("PMS_OPENAI_API_KEY", "")
PMS_OPENAI_MODEL = os.getenv("PMS_OPENAI_MODEL", "")
PMS_AI_PROJECTS = frozenset(slug.strip() for slug in os.getenv("PMS_AI_PROJECTS", "").split(",")
                            if slug.strip())
