import os
import secrets


def _bool(value, default=False):
    return default if value is None else value.strip().lower() in {"1", "true", "yes", "on"}


class Settings:
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    DEBUG = _bool(os.environ.get("FLASK_DEBUG"), default=False)
    HOST = os.environ.get("HOST", "127.0.0.1")
    PORT = int(os.environ.get("PORT", "5000"))
    DATABASE_PATH = os.environ.get("DATABASE_PATH", "loja.db")
    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*")
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")
    ENABLE_ADMIN_ENDPOINTS = _bool(os.environ.get("ENABLE_ADMIN_ENDPOINTS"), default=False)
    APP_VERSION = "1.0.0"
