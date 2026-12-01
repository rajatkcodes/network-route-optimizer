"""Settings are driven entirely by environment variables (12-factor), so the same
image runs under docker compose, in CI and on AWS ECS without code changes."""

import os
from pathlib import Path

import pymysql

BASE_DIR = Path(__file__).resolve().parent.parent


def env(name, default=None):
    return os.environ.get(name, default)


def env_bool(name, default=False):
    return env(name, str(default)).lower() in {"1", "true", "yes"}


SECRET_KEY = env("DJANGO_SECRET_KEY", "dev-only-insecure-key")
DEBUG = env_bool("DJANGO_DEBUG", False)
ALLOWED_HOSTS = [h.strip() for h in env("DJANGO_ALLOWED_HOSTS", "*").split(",") if h.strip()]

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "rest_framework",
    # Project apps
    "network",
    "routing",
    "history",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # Probes are answered here and never reach request logging (or ALLOWED_HOSTS),
    # so an ALB hitting the task IP directly still gets a health response.
    "route_optimizer_service.middleware.healthcheck.HealthCheckMiddleware",
    "route_optimizer_service.middleware.request_logging.RequestLoggingMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "route_optimizer_service.urls"
WSGI_APPLICATION = "route_optimizer_service.wsgi.application"

# --- Relational store (nodes, edges, graph revision): MySQL -----------------
# Django checks the mysqlclient version; PyMySQL is a pure-Python drop-in.
pymysql.version_info = (2, 2, 1, "final", 0)
pymysql.install_as_MySQLdb()

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": env("SQL_DATABASE_NAME", "routes"),
        "USER": env("SQL_DATABASE_USER", "routes"),
        "PASSWORD": env("SQL_DATABASE_PASSWORD", ""),
        "HOST": env("SQL_DATABASE_HOST", "db"),
        "PORT": env("SQL_DATABASE_PORT", "3306"),
        "OPTIONS": {"charset": "utf8mb4", "isolation_level": "read committed"},
        "TEST": {"CHARSET": "utf8mb4", "COLLATION": "utf8mb4_bin"},
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Document store (route query history): MongoDB --------------------------
MONGO_URI = env("MONGO_URI", "mongodb://mongo:27017")
MONGO_DB_NAME = env("MONGO_DB_NAME", "routes")
MONGO_TIMEOUT_MS = int(env("MONGO_TIMEOUT_MS", "2000"))

# --- Pluggable strategies (resolved by factories) ---------------------------

HISTORY_DEFAULT_LIMIT = 50
HISTORY_MAX_LIMIT = 500

REST_FRAMEWORK = {
    "EXCEPTION_HANDLER": "route_optimizer_service.exceptions.exception_handler",
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "COERCE_DECIMAL_TO_STRING": False,
    "UNAUTHENTICATED_USER": None,
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": [],
}

USE_TZ = True
TIME_ZONE = "UTC"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"plain": {"format": "%(asctime)s %(levelname)s %(name)s %(message)s"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "plain"}},
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", "INFO")},
}
