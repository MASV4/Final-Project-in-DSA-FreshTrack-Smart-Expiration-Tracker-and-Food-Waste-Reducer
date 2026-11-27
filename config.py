"""Application configuration for FreshTrack."""
import os
import secrets
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _load_secret_key() -> str:
    """Use SECRET_KEY from the environment, else a random key persisted in instance/."""
    env_key = os.environ.get("SECRET_KEY")
    if env_key:
        return env_key
    key_file = BASE_DIR / "instance" / "secret_key"
    key_file.parent.mkdir(exist_ok=True)
    if key_file.exists():
        return key_file.read_text().strip()
    key = secrets.token_hex(32)
    key_file.write_text(key)
    os.chmod(key_file, 0o600)
    return key


class Config:
    SECRET_KEY = _load_secret_key()
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{BASE_DIR / 'database' / 'freshtrack.db'}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    UPLOAD_FOLDER = str(BASE_DIR / "uploads")
    CHART_FOLDER = str(BASE_DIR / "generated_charts")
    MAX_CONTENT_LENGTH = 4 * 1024 * 1024  # 4 MB uploads
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

    CURRENCY_SYMBOL = os.environ.get("FRESHTRACK_CURRENCY", "$")

    # Session / cookie hardening
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("FRESHTRACK_HTTPS", "0") == "1"
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_DURATION = timedelta(days=14)
    PERMANENT_SESSION_LIFETIME = timedelta(days=14)

    # Password reset. No e-mail server is configured, so (for demos / academic
    # use) the reset link is shown on screen. Set to False once e-mail is wired up.
    SHOW_RESET_LINK = os.environ.get("FRESHTRACK_SHOW_RESET_LINK", "1") == "1"
    RESET_TOKEN_MAX_AGE = 3600  # seconds

    WTF_CSRF_TIME_LIMIT = None
