import os
from pathlib import Path

from dotenv import load_dotenv


# --------------------------------------------------
# Project directories
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BASE_DIR.parent

load_dotenv(ROOT_DIR / ".env")


# --------------------------------------------------
# Security configuration
# --------------------------------------------------

SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]

# Technical error pages can include request data, webhook URLs and local variables.
DEBUG = False

ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv(
        "ALLOWED_HOSTS", "localhost,127.0.0.1"
    ).split(",")
    if host.strip()
]


# --------------------------------------------------
# Installed applications
# --------------------------------------------------

INSTALLED_APPS = [
    # Django applications
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # Third-party applications
    "rest_framework",
    "rest_framework.authtoken",
    "corsheaders",

    # AutomateFlow applications
    "accounts",
    "workflows",
    "executions",
    "credentials",
    "copilot",
]


# --------------------------------------------------
# Middleware
# --------------------------------------------------

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "webhook": {"()": "django.utils.log.CallbackFilter",
                    "callback": "ext://engine.redactor.hide_webhook_path"},
    },
    "loggers": {
        "django.server": {"filters": ["webhook"], "handlers": ["safe_console"], "propagate": False, "level": "INFO"},
        "django.request": {"filters": ["webhook"], "handlers": ["safe_console"], "propagate": False, "level": "WARNING"},
    },
    "handlers": {"safe_console": {"class": "logging.StreamHandler"}},
}

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


ROOT_URLCONF = "automateflow.urls"


# --------------------------------------------------
# Django templates
# --------------------------------------------------

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]


WSGI_APPLICATION = "automateflow.wsgi.application"
ASGI_APPLICATION = "automateflow.asgi.application"


# --------------------------------------------------
# Database configuration
# --------------------------------------------------

DB_ENGINE = os.getenv("DB_ENGINE", "sqlite")

if DB_ENGINE == "postgresql":

    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ["DB_NAME"],
            "USER": os.environ["DB_USER"],
            "PASSWORD": os.environ["DB_PASSWORD"],
            "HOST": os.environ["DB_HOST"],
            "PORT": os.getenv("DB_PORT", "5432"),
            "CONN_MAX_AGE": 60,
            "OPTIONS": {
                "sslmode": os.getenv("DB_SSLMODE", "require"),
            },
        }
    }

elif DB_ENGINE == "sqlite":

    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": os.getenv("AUTOMATEFLOW_SQLITE_PATH") or BASE_DIR / "db.sqlite3",
            # SQLite ignores select_for_update. Acquire the write lock before
            # reading a queue or webhook row so concurrent writers wait their turn.
            "OPTIONS": {"transaction_mode": "IMMEDIATE"},
        }
    }

else:
    raise ValueError("Unsupported database engine.")


# --------------------------------------------------
# Password validation
# --------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "MinimumLengthValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "NumericPasswordValidator"
        ),
    },
]


# --------------------------------------------------
# Django REST Framework
# --------------------------------------------------

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.TokenAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
}


# --------------------------------------------------
# React frontend communication
# --------------------------------------------------

CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

CORS_ALLOW_ALL_ORIGINS = False


# --------------------------------------------------
# Gemini AI configuration
# --------------------------------------------------

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "")


# --------------------------------------------------
# Credential encryption
# --------------------------------------------------

FERNET_KEY = os.getenv("FERNET_KEY", "")


# --------------------------------------------------
# Local email configuration
# --------------------------------------------------

EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"

EMAIL_HOST = os.getenv("EMAIL_HOST", "127.0.0.1")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "1025"))

EMAIL_HOST_USER = ""
EMAIL_HOST_PASSWORD = ""

EMAIL_USE_TLS = False
EMAIL_USE_SSL = False
EMAIL_TIMEOUT = 10

DEFAULT_FROM_EMAIL = os.getenv(
    "DEFAULT_FROM_EMAIL",
    "automateflow@example.test",
)


# --------------------------------------------------
# Workflow execution limits
# --------------------------------------------------

MAX_WORKFLOW_NODES = int(
    os.getenv("MAX_WORKFLOW_NODES", "30")
)

RELIABILITY_DEMO = os.getenv("AUTOMATEFLOW_RELIABILITY_DEMO") == "1"

MAX_STEP_ATTEMPTS = int(
    os.getenv("MAX_STEP_ATTEMPTS", "3")
)

MAX_RUN_SECONDS = int(
    os.getenv("MAX_RUN_SECONDS", "300")
)

MAX_HTTP_TIMEOUT = int(
    os.getenv("MAX_HTTP_TIMEOUT", "15")
)

MAX_AI_CALLS = int(
    os.getenv("MAX_AI_CALLS", "10")
)

MAX_AI_OUTPUT_TOKENS = int(
    os.getenv("MAX_AI_OUTPUT_TOKENS", "2048")
)

MAX_AI_COST = float(
    os.getenv("MAX_AI_COST", "0.10")
)


# --------------------------------------------------
# Reject invalid limits before accepting work or starting a worker.
from django.core.exceptions import ImproperlyConfigured

for limit_name in ("MAX_WORKFLOW_NODES", "MAX_STEP_ATTEMPTS", "MAX_RUN_SECONDS",
                   "MAX_HTTP_TIMEOUT", "MAX_AI_CALLS", "MAX_AI_OUTPUT_TOKENS"):
    if not 1 <= globals()[limit_name] <= 2147483647:
        raise ImproperlyConfigured(f"{limit_name} must be a positive 32-bit integer.")
if not 0 < MAX_AI_COST < 10000:
    raise ImproperlyConfigured("MAX_AI_COST must be positive and fit the run cost field.")

# Internationalization
# --------------------------------------------------

LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True


# --------------------------------------------------
# Static files
# --------------------------------------------------

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
