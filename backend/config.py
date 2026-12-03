"""
Centralized application configuration.
Supports environment-based configuration via python-dotenv.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Base directory for the backend
BASE_DIR = Path(__file__).resolve().parent

# Load .env from project root if present
ENV_PATH = BASE_DIR.parent / ".env"
load_dotenv(dotenv_path=ENV_PATH)

# Database Configuration
# Default: SQLite file for local development/testing; Override via DATABASE_URL for PostgreSQL
DEFAULT_SQLITE_PATH = BASE_DIR / "quiz_system.db"
DEFAULT_DB_URL = f"sqlite:///{DEFAULT_SQLITE_PATH.as_posix()}"

DATABASE_URL: str = os.getenv("DATABASE_URL", DEFAULT_DB_URL)

# Authentication & Security
# Loads from environment variable with a dev-only fallback per 12-factor standards
SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-secret-key-change-in-prod")
SESSION_COOKIE_NAME: str = "quiz_session"
ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
COOKIE_SECURE: bool = os.getenv("COOKIE_SECURE", "false").lower() in ("true", "1", "yes")
BILLING_WEBHOOK_SECRET: str = os.getenv("BILLING_WEBHOOK_SECRET", "dev-billing-webhook-secret")
APP_ENV: str = os.getenv("QUIZZUP_ENV", "development").strip().lower()

INSECURE_DEFAULT_SECRETS = frozenset({
    "dev-secret-key-change-in-prod",
    "change-me",
    "secret",
    "",
})


def validate_production_security(
    env_name: Optional[str] = None, secret_key: Optional[str] = None
) -> None:
    """Reject default or weak SECRET_KEY when running in production environment (NFR-12)."""
    mode = (env_name if env_name is not None else os.getenv("QUIZZUP_ENV", APP_ENV)).strip().lower()
    key = secret_key if secret_key is not None else os.getenv("SECRET_KEY", SECRET_KEY)
    if mode == "production":
        if not key or key in INSECURE_DEFAULT_SECRETS or len(key) < 32:
            raise RuntimeError(
                "CRITICAL SECURITY ERROR: Non-default SECRET_KEY (>= 32 characters) is required when QUIZZUP_ENV=production."
            )

