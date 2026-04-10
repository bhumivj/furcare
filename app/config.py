"""
FurCare Pro — Configuration
Pure Python. No external packages except python-dotenv.
Compatible with Python 3.8 through 3.14+.
"""
import os
import secrets
from dotenv import load_dotenv

load_dotenv()   # reads .env file if present


class Config:
    """Base configuration."""

    # ── Security ──────────────────────────────────────────────
    # Fallback to a random key if env var missing
    # (random key means sessions reset on server restart — fine for dev)
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

    # ── Database ──────────────────────────────────────────────
    # sqlite3 file path — relative to project root
    DATABASE_PATH = os.environ.get("DATABASE_PATH", "furcare.db")

    # ── File Uploads ──────────────────────────────────────────
    UPLOAD_FOLDER      = os.environ.get("UPLOAD_FOLDER", "app/static/uploads")
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_CONTENT_LENGTH", 2 * 1024 * 1024))  # 2 MB
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

    # ── CSRF ──────────────────────────────────────────────────
    # Manual CSRF using Python's secrets module (no Flask-WTF needed)
    WTF_CSRF_ENABLED  = True
    CSRF_TOKEN_LENGTH = 32

    # ── Admin ─────────────────────────────────────────────────
    ADMIN_EMAIL    = os.environ.get("ADMIN_EMAIL",    "admin@furcare.com")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "Admin@1234")

    # ── Session ───────────────────────────────────────────────
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG                 = False
    SESSION_COOKIE_SECURE = True       # HTTPS only in production


class TestingConfig(Config):
    TESTING                  = True
    DATABASE_PATH            = "/tmp/furcare_test.db"   # temp file for tests
    WTF_CSRF_ENABLED         = False
    SECRET_KEY               = "test-secret-key"


_config_map = {
    "development": DevelopmentConfig,
    "production":  ProductionConfig,
    "testing":     TestingConfig,
}


def get_config():
    env = os.environ.get("FLASK_ENV", "development").lower()
    return _config_map.get(env, DevelopmentConfig)
