import os
import re
import warnings


BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DEFAULT_SECRET_KEY = "change-this-secret-key-in-production"
DEFAULT_JWT_SECRET_KEY = "change-this-jwt-secret-in-production"


def resolve_database_uri(db_url: str | None = None) -> str:
    """Single source of truth for SQLAlchemy database URI resolution."""
    raw = os.environ.get("DATABASE_URL") if db_url is None else db_url
    if raw:
        cleaned = re.sub(r"\s+", "", raw)
        if cleaned.startswith("postgres://"):
            return cleaned.replace("postgres://", "postgresql+psycopg://", 1)
        if cleaned.startswith("postgresql://"):
            return cleaned.replace("postgresql://", "postgresql+psycopg://", 1)
        return cleaned
    return f"sqlite:///{os.path.join(BASE_DIR, 'database.db')}"


def is_production_env() -> bool:
    return bool(os.environ.get("RENDER") or os.environ.get("FLASK_ENV") == "production")


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", DEFAULT_SECRET_KEY)
    SQLALCHEMY_DATABASE_URI = resolve_database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 280,
        "pool_size": 5,
        "max_overflow": 2,
        "pool_timeout": 30,
    }
    WTF_CSRF_TIME_LIMIT = None
    ITEMS_PER_PAGE = 10
    TIMEZONE = os.environ.get("APP_TIMEZONE", "Asia/Bangkok")

    # PWA / API Configurations
    CORS_ORIGINS = [
        o.strip()
        for o in os.environ.get(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5000,http://127.0.0.1:5000",
        ).split(",")
        if o.strip()
    ]
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", DEFAULT_JWT_SECRET_KEY)
    JWT_EXPIRY_HOURS = 24
    RATE_LIMIT_ENABLED = os.environ.get("RATE_LIMIT_ENABLED", "1") != "0"

    @classmethod
    def warn_if_insecure_defaults(cls) -> None:
        if not is_production_env():
            return
        if cls.SECRET_KEY == DEFAULT_SECRET_KEY:
            warnings.warn(
                "SECRET_KEY is using the default value in production! Set SECRET_KEY env var.",
                RuntimeWarning,
                stacklevel=2,
            )
        if cls.JWT_SECRET_KEY == DEFAULT_JWT_SECRET_KEY:
            warnings.warn(
                "JWT_SECRET_KEY is using the default value in production! Set JWT_SECRET_KEY env var.",
                RuntimeWarning,
                stacklevel=2,
            )

