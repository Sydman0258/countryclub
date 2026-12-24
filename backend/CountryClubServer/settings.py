"""
Django settings for CountryClubServer.
"""

import os
import sys
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

# ==================================================
# BASE DIRECTORY & ENVIRONMENT
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


def env_list(name, default=None):
    value = os.getenv(name)

    if not value:
        return default or []

    return [item.strip() for item in value.split(",") if item.strip()]


# ==================================================
# SECURITY
# ==================================================

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY")

if not SECRET_KEY:
    raise ValueError("DJANGO_SECRET_KEY is missing from .env")

DEBUG = os.getenv("DJANGO_DEBUG", "False").lower() in ("true", "1", "yes")

ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", ["localhost", "127.0.0.1"])

CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")

# The Next.js frontend proxies /api to this server, so the browser's Origin is the
# frontend's own (port 3000). Trust it in development without touching .env.
if DEBUG:
    for _origin in ("http://localhost:3000", "http://127.0.0.1:3000"):
        if _origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(_origin)


# ==================================================
# APPLICATIONS
# ==================================================

INSTALLED_APPS = [
    # Django
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party
    "rest_framework",
    "drf_spectacular",
    "axes",
    "django_otp",
    "django_otp.plugins.otp_totp",
    "django_otp.plugins.otp_static",
    # Local
    "accounts",
    "properties",
    "bookings",
    "reviews",
    "common",
]

AUTH_USER_MODEL = "accounts.User"


# ==================================================
# MIDDLEWARE
# ==================================================

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",
]


# ==================================================
# URL CONFIGURATION
# ==================================================

ROOT_URLCONF = "CountryClubServer.urls"

WSGI_APPLICATION = "CountryClubServer.wsgi.application"

ASGI_APPLICATION = "CountryClubServer.asgi.application"


# ==================================================
# TEMPLATES
# ==================================================

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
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


# ==================================================
# DATABASE
# ==================================================

DATABASE_ENGINE = os.getenv("DATABASE_ENGINE", "django.db.backends.sqlite3")

DATABASE_NAME = os.getenv("DATABASE_NAME", "db.sqlite3")

DATABASES = {
    "default": {
        "ENGINE": DATABASE_ENGINE,
        "NAME": (
            BASE_DIR / DATABASE_NAME
            if DATABASE_ENGINE == "django.db.backends.sqlite3"
            else DATABASE_NAME
        ),
        # IMMEDIATE makes SQLite take the write lock when a transaction
        # begins, so concurrent booking requests are serialised instead of
        # both reading "available" and then conflicting.
        "OPTIONS": {
            "timeout": 20,
            "transaction_mode": "IMMEDIATE",
        }
        if DATABASE_ENGINE == "django.db.backends.sqlite3"
        else {},
    }
}


# ==================================================
# PASSWORD VALIDATION
# ==================================================

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
        ),
    },
    {
        "NAME": ("django.contrib.auth.password_validation.MinimumLengthValidator"),
        "OPTIONS": {"min_length": 10},
    },
    {
        "NAME": ("django.contrib.auth.password_validation.CommonPasswordValidator"),
    },
    {
        "NAME": ("django.contrib.auth.password_validation.NumericPasswordValidator"),
    },
]

AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = timedelta(minutes=15)
AXES_LOCKOUT_PARAMETERS = ["username"]  # changing IP doesn't help
AXES_RESET_ON_SUCCESS = True
AXES_RESET_COOL_OFF_ON_FAILURE_DURING_LOCKOUT = False
AXES_USERNAME_CALLABLE = "accounts.lockout.axes_username"
AXES_HTTP_RESPONSE_CODE = 429
SILENCED_SYSTEM_CHECKS = ["axes.W006"]

# Fast hasher for the test run only (never active under runserver/WSGI).
if "test" in sys.argv[1:2]:
    PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


# ==================================================
# DJANGO REST FRAMEWORK
# ==================================================

DEFAULT_RENDERERS = ["rest_framework.renderers.JSONRenderer"]

if DEBUG:
    DEFAULT_RENDERERS.append("rest_framework.renderers.BrowsableAPIRenderer")

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    # Number of trusted reverse proxies in front of Django. 0 ignores the
    # client-supplied X-Forwarded-For header, which is otherwise spoofable and
    # would let anyone dodge every rate limit. See README "Deployment".
    "NUM_PROXIES": int(os.getenv("DJANGO_NUM_PROXIES", "0")),
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_PAGINATION_CLASS": ("rest_framework.pagination.PageNumberPagination"),
    "PAGE_SIZE": 20,
    "DEFAULT_RENDERER_CLASSES": DEFAULT_RENDERERS,
    # Scoped throttles are attached to sensitive views explicitly.
    # NOTE: counters live in Django's cache. The default per-process cache is
    # fine for development; use a shared cache (e.g. Redis) in production.
    "DEFAULT_THROTTLE_RATES": {
        "register": "10/hour",
        "login": "10/min",
        "login-account": "20/hour",
        "admin-login": "10/min",
        "password-change": "5/hour",
        "availability": "60/min",
        "booking-create": "20/hour",
        "review-create": "10/hour",
    },
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}
REST_FRAMEWORK["NUM_PROXIES"] = 0
SPECTACULAR_SETTINGS = {
    "TITLE": "Country Club API",
    "DESCRIPTION": """
        Official REST API documentation for Country Club.

        This API provides endpoints for:
        - User registration and authentication
        - User profile management
        - Property management
        - Booking management
        - Reviews and ratings
    """,
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    # The API map is public in development and staff-only otherwise.
    "SERVE_PERMISSIONS": [
        "rest_framework.permissions.AllowAny"
        if DEBUG
        else "rest_framework.permissions.IsAdminUser"
    ],
    # Swagger UI
    "SWAGGER_UI_SETTINGS": {
        "deepLinking": True,
        "persistAuthorization": True,
        "displayRequestDuration": True,
        "filter": True,
        "tryItOutEnabled": True,
    },
}

# ==================================================
# INTERNATIONALIZATION
# ==================================================

LANGUAGE_CODE = os.getenv("DJANGO_LANGUAGE_CODE", "en-us")

TIME_ZONE = os.getenv("DJANGO_TIME_ZONE", "Asia/Kathmandu")

USE_I18N = True

USE_TZ = True


# ==================================================
# STATIC FILES
# ==================================================

STATIC_URL = "/static/"

STATIC_ROOT = BASE_DIR / "staticfiles"


# ==================================================
# MEDIA FILES
# ==================================================

MEDIA_URL = "/media/"

MEDIA_ROOT = BASE_DIR / "media"


# ==================================================
# FILE UPLOAD LIMITS
# ==================================================

# NOTE: FILE_UPLOAD_MAX_MEMORY_SIZE is only the threshold above which an
# upload is streamed to a temp file instead of held in memory. It does NOT
# reject large files. The real image limit is MAX_IMAGE_UPLOAD_SIZE below,
# enforced by common.validators.validate_image_upload.
FILE_UPLOAD_MAX_MEMORY_SIZE = int(os.getenv("MAX_UPLOAD_SIZE", 5242880))

MAX_IMAGE_UPLOAD_SIZE = int(os.getenv("MAX_IMAGE_UPLOAD_SIZE", 5242880))

MAX_GALLERY_IMAGES = int(os.getenv("MAX_GALLERY_IMAGES", 20))

DATA_UPLOAD_MAX_MEMORY_SIZE = int(os.getenv("MAX_REQUEST_SIZE", 10485760))


# ==================================================
# BOOKING RULES
# ==================================================

BOOKING_MAX_NIGHTS = int(os.getenv("BOOKING_MAX_NIGHTS", 30))

# Unconfirmed bookings block dates, so cap how many one guest can hold.
BOOKING_MAX_PENDING = int(os.getenv("BOOKING_MAX_PENDING", 5))


# ==================================================
# EMAIL CONFIGURATION
# ==================================================

EMAIL_BACKEND = os.getenv(
    "EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend"
)

EMAIL_HOST = os.getenv("EMAIL_HOST", "")

EMAIL_PORT = int(os.getenv("EMAIL_PORT", 587))

EMAIL_USE_TLS = os.getenv("EMAIL_USE_TLS", "True").lower() == "true"

EMAIL_USE_SSL = os.getenv("EMAIL_USE_SSL", "False").lower() == "true"

EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")

EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")

DEFAULT_FROM_EMAIL = os.getenv(
    "DEFAULT_FROM_EMAIL", "Country Club <noreply@countryclub.com>"
)


# ==================================================
# SESSION & COOKIE SECURITY
# ==================================================

SESSION_COOKIE_HTTPONLY = True

CSRF_COOKIE_HTTPONLY = True

SESSION_COOKIE_SAMESITE = "Lax"

CSRF_COOKIE_SAMESITE = "Lax"

SESSION_COOKIE_SECURE = (
    os.getenv("SESSION_COOKIE_SECURE", str(not DEBUG)).lower() == "true"
)

CSRF_COOKIE_SECURE = os.getenv("CSRF_COOKIE_SECURE", str(not DEBUG)).lower() == "true"


# ==================================================
# SECURITY HEADERS
# ==================================================

SECURE_CONTENT_TYPE_NOSNIFF = True

SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

X_FRAME_OPTIONS = "DENY"

SECURE_SSL_REDIRECT = os.getenv("SECURE_SSL_REDIRECT", "False").lower() == "true"

# Only enable behind a proxy that overwrites X-Forwarded-Proto.
if os.getenv("DJANGO_TRUST_PROXY_SSL", "False").lower() == "true":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", 0))

if SECURE_HSTS_SECONDS:
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = False


# ==================================================
# DEFAULT PRIMARY KEY
# ==================================================

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
MIDDLEWARE.insert(
    MIDDLEWARE.index("django.contrib.auth.middleware.AuthenticationMiddleware") + 1,
    "django_otp.middleware.OTPMiddleware",
)
