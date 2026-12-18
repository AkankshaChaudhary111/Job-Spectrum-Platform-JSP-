# =============================================================
#  JSP – Job Spectrum Platform
#  config.py
#
#  Environment variables take precedence over defaults.
#  Create a  .env  file in the project root and load it with
#  python-dotenv, or export variables before running Flask.
#
#  NEVER commit real credentials to version control.
# =============================================================

import os
from datetime import timedelta

# Optional: load .env automatically
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass   # python-dotenv not installed; rely on shell env vars


class Config:
    # ── Security ──────────────────────────────────────────────
    # Change this to a long random string in production.
    # Generate one with:  python -c "import secrets; print(secrets.token_hex(32))"
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-me-before-production")

    # ── Database ──────────────────────────────────────────────
    # Format: mysql+pymysql://user:password@host:port/dbname
    SQLALCHEMY_DATABASE_URI = os.environ.get(
    "DATABASE_URL",
    "mysql+pymysql://root:AKA_11122005%40194p@localhost:3306/jsp_platform?charset=utf8mb4",
)
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_recycle": 280,       # recycle connections before MySQL 5-min timeout
        "pool_pre_ping": True,     # verify connection health before use
    }

    # ── File uploads ──────────────────────────────────────────
    MAX_CONTENT_LENGTH = 25 * 1024 * 1024   # 25 MB hard limit per request

    UPLOAD_FOLDER = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "static", "uploads",
    )

    ALLOWED_RESUME_EXTENSIONS     = {"pdf", "doc", "docx"}
    ALLOWED_IMAGE_EXTENSIONS      = {"jpg", "jpeg", "png", "webp"}
    ALLOWED_TRANSCRIPT_EXTENSIONS = {"pdf", "jpg", "jpeg", "png"}

    # ── Session / cookie ──────────────────────────────────────
    PERMANENT_SESSION_LIFETIME  = timedelta(days=7)
    SESSION_COOKIE_HTTPONLY     = True
    SESSION_COOKIE_SAMESITE     = "Lax"
    # Set to True in production (HTTPS only):
    SESSION_COOKIE_SECURE       = os.environ.get("HTTPS", "false").lower() == "true"

    # ── Flask-Login ───────────────────────────────────────────
    # Handled in utils/auth_helpers.py
    REMEMBER_COOKIE_DURATION    = timedelta(days=14)
    REMEMBER_COOKIE_HTTPONLY    = True
    REMEMBER_COOKIE_SECURE      = SESSION_COOKIE_SECURE

    # ── Logging ───────────────────────────────────────────────
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")


class DevelopmentConfig(Config):
    DEBUG   = True
    TESTING = False
    SESSION_COOKIE_SECURE = False


class ProductionConfig(Config):
    DEBUG   = False
    TESTING = False
    SESSION_COOKIE_SECURE = True

    SECRET_KEY = os.environ.get(
        "SECRET_KEY",
        "change-me-before-production"
    )

class TestingConfig(Config):
    TESTING = True
    DEBUG   = True
    # Use an in-memory SQLite DB for unit tests so MySQL is not required
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED        = False
    SESSION_COOKIE_SECURE   = False