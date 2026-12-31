import os
from pathlib import Path

import dj_database_url


BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "development-only-secret-key")
DEBUG = os.getenv("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = [host.strip() for host in os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if host.strip()]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework.authtoken",
    "accounts",
    "notices",
    "marksheets",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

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
    }
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=60,
    )
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = os.getenv("DJANGO_TIME_ZONE", "Asia/Kathmandu")
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.TokenAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
}


def _env_list(name, default):
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


# Institution details and grading rules. Every default is a fictional sample.
MARKSHEET_ASSET_DIR = BASE_DIR / "marksheets" / "templates" / "marksheets" / "assets"
MARKSHEET_INSTITUTION_NAME = os.getenv("MARKSHEET_INSTITUTION_NAME", "Sample College")
MARKSHEET_LOGO_PATH = Path(os.getenv("MARKSHEET_LOGO_PATH") or MARKSHEET_ASSET_DIR / "marksheet_logo.png").resolve()
MARKSHEET_SIGNATURE_PATH = Path(os.getenv("MARKSHEET_SIGNATURE_PATH") or MARKSHEET_ASSET_DIR / "signature.png").resolve()
MARKSHEET_SIGNATORY = os.getenv("MARKSHEET_SIGNATORY", "Examination Department")
MARKSHEET_TITLE = os.getenv("MARKSHEET_TITLE", "Result Mid Term")
# Accepted spreadsheet headings for the student ID. The first one is the label shown to users.
MARKSHEET_STUDENT_ID_COLUMNS = _env_list("MARKSHEET_STUDENT_ID_COLUMNS", "Roll Number,Roll No,Student ID")
MARKSHEET_SUBJECTS = _env_list(
    "MARKSHEET_SUBJECTS", "English,Mathematics,Science,Social Studies,Computer Science"
)
MARKSHEET_PASS_MARK = int(os.getenv("MARKSHEET_PASS_MARK", "16"))
MARKSHEET_MAX_MARK = int(os.getenv("MARKSHEET_MAX_MARK", "30"))
MARKSHEET_DEFAULT_SEMESTER = os.getenv("MARKSHEET_DEFAULT_SEMESTER", "1")
MARKSHEET_DEFAULT_INTAKE = os.getenv("MARKSHEET_DEFAULT_INTAKE", "Spring 2025")

MAIL_SEND_DELAY_SECONDS = float(os.getenv("MAIL_SEND_DELAY_SECONDS", "1"))
MAIL_SMTP_TIMEOUT_SECONDS = int(os.getenv("MAIL_SMTP_TIMEOUT_SECONDS", "30"))
