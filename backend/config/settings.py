import os
from pathlib import Path

import corsheaders
import corsheaders.defaults
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent.parent
if not os.getenv("DJANGO_SECRET_KEY"):
    load_dotenv(BASE_DIR.parent / ".env", override=False)


def env_bool(name, default=False):
    value = os.getenv(name)
    if value is None:
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def env_list(name, default=None):
    value = os.getenv(name)
    if value is None:
        return [] if default is None else default
    return [item.strip() for item in value.split(",") if item.strip()]


SECRET_KEY = os.getenv("DJANGO_SECRET_KEY")
if not SECRET_KEY:
    raise ImproperlyConfigured("DJANGO_SECRET_KEY is required.")

DEBUG = env_bool("DJANGO_DEBUG", False)
SERVER_HOST = os.getenv("SERVER_HOST", "localhost")
ALLOWED_HOSTS = list(dict.fromkeys(env_list("DJANGO_ALLOWED_HOSTS") + [SERVER_HOST]))

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.staticfiles",
    "rest_framework",
    "corsheaders",
    "drf_spectacular",
    "apps.common",
    "apps.registrations",
    "apps.authentication",
    "claims.apps.ClaimsConfig",
    "messaging.apps.MessagingConfig",
    "officer.apps.OfficerConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "config.middleware.RequestSignatureMiddleware",
]

DB_ENGINE = os.getenv("DB_ENGINE", "postgres").strip().lower()

if DB_ENGINE == "sqlite":
    sqlite_path = os.getenv("SQLITE_PATH", str(BASE_DIR / "db.sqlite3"))
    DATABASES = {
        alias: {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": sqlite_path,
        }
        for alias in ("platform", "claims", "officer", "migrator")
    }
else:
    database_name = os.getenv("DB_NAME", os.getenv("POSTGRES_DB", "chdc"))
    database_host = os.getenv("DB_HOST", os.getenv("POSTGRES_HOST", "localhost"))
    database_port = os.getenv("DB_PORT", os.getenv("POSTGRES_PORT", "5432"))
    DATABASES = {}
    for alias, role in (
        ("platform", "COUNSELING_APP"),
        ("claims", "CLAIM_STEP"),
        ("officer", "OFFICER_APP"),
        ("migrator", "MIGRATOR"),
    ):
        DATABASES[alias] = {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": database_name,
            "USER": os.getenv(f"{role}_DB_USER", role.lower()),
            "PASSWORD": os.getenv(f"{role}_DB_PASSWORD", ""),
            "HOST": database_host,
            "PORT": database_port,
        }

DATABASES["default"] = {**DATABASES["migrator"]}
for alias in ("platform", "claims", "officer", "migrator"):
    DATABASES[alias].setdefault("TEST", {})["MIRROR"] = "default"

DATABASE_ROUTERS = ["config.db_router.ExplicitDatabaseRouter"]

AUTH_USER_MODEL = "authentication.User"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator", "OPTIONS": {"user_attributes": ("username",)}},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Africa/Lagos"
USE_TZ = True
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "chdc-m3",
    }
}

CORS_ALLOWED_ORIGINS = env_list("CORS_ALLOWED_ORIGINS")
CORS_ALLOW_HEADERS = (*corsheaders.defaults.default_headers, "ngrok-skip-browser-warning")

THROTTLE_REGISTRATION = os.getenv("THROTTLE_REGISTRATION", "10/minute")
THROTTLE_OTP_REQUEST = os.getenv("THROTTLE_OTP_REQUEST", "10/minute")
THROTTLE_OTP_VERIFY = os.getenv("THROTTLE_OTP_VERIFY", "10/minute")
THROTTLE_PASSWORD_RESET_REQUEST = os.getenv("THROTTLE_PASSWORD_RESET_REQUEST", "10/minute")
THROTTLE_PASSWORD_RESET_VERIFY = os.getenv("THROTTLE_PASSWORD_RESET_VERIFY", "10/minute")
THROTTLE_SETUP = os.getenv("THROTTLE_SETUP", "10/minute")
THROTTLE_LOGIN = os.getenv("THROTTLE_LOGIN", "10/minute")

REST_FRAMEWORK = {
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.AllowAny",
    ],
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
    ],
    "DEFAULT_PARSER_CLASSES": [
        "rest_framework.parsers.JSONParser",
    ],
    "EXCEPTION_HANDLER": "common.errors.api_exception_handler",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_THROTTLE_CLASSES": [],
    "DEFAULT_THROTTLE_RATES": {
        "registration": THROTTLE_REGISTRATION,
        "otp_request": THROTTLE_OTP_REQUEST,
        "otp_verify": THROTTLE_OTP_VERIFY,
        "password_reset_request": THROTTLE_PASSWORD_RESET_REQUEST,
        "password_reset_verify": THROTTLE_PASSWORD_RESET_VERIFY,
        "setup": THROTTLE_SETUP,
        "login": THROTTLE_LOGIN,
    },
}

SPECTACULAR_SETTINGS = {
    "TITLE": "CHDC E-Counselling API",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

DJANGO_ENV = os.getenv("DJANGO_ENV", "development").lower()
COOKIE_SECURE = env_bool("COOKIE_SECURE", True)
if not COOKIE_SECURE and DJANGO_ENV not in {"test", "development", "staging"}:
    raise ImproperlyConfigured("COOKIE_SECURE=false is not allowed in production.")

SMS_BACKEND = os.getenv("SMS_BACKEND", "memory")
ALERT_BACKEND = os.getenv("ALERT_BACKEND", "smtp")
if DJANGO_ENV == "production" and SMS_BACKEND == "mailbox":
    raise ImproperlyConfigured("SMS_BACKEND=mailbox is not allowed in production.")

EMAIL_HOST = os.getenv("EMAIL_HOST", "localhost")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "1025"))
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", False)
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "platform@platform.test")
ADMIN_ALERT_EMAIL = os.getenv("ADMIN_ALERT_EMAIL", "admin@platform.test")

HMAC_CODE_SECRET = os.getenv("HMAC_CODE_SECRET")
if HMAC_CODE_SECRET is None and DJANGO_ENV in {"test", "development"}:
    HMAC_CODE_SECRET = SECRET_KEY
if not HMAC_CODE_SECRET:
    raise ImproperlyConfigured("HMAC_CODE_SECRET is required.")

SIGNED_PATH_PREFIXES = env_list(
    "SIGNED_PATH_PREFIXES",
    [
        "/api/v1/claims/activate/",
        "/api/v1/claims/link-existing/",
        "/api/v1/auth/login/",
        "/api/v1/account/",
    ],
)

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "%(asctime)s %(levelname)s %(name)s %(message)s",
        }
    },
    "filters": {
        "no-sensitive-request-data": {
            "()": "config.logging.NoSensitiveRequestFilter",
        }
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
            "filters": ["no-sensitive-request-data"],
        }
    },
    "root": {"handlers": ["console"], "level": "INFO"},
    "loggers": {
        "chdc": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "django.request": {"handlers": ["console"], "level": "WARNING", "propagate": False},
        "django.server": {"handlers": [], "propagate": False},
    },
}

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"
STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / "staticfiles"
