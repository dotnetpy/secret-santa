"""Application settings, read from environment variables (or a local .env file)."""

from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Postgres connection string (Neon pooled URL in production).
    database_url: str = "postgresql+psycopg://localhost/secret_santa"

    # The admin lives in env vars only, never in the database.
    admin_username: str = "admin"
    admin_password_hash: str = ""

    # Signs the session cookie (JWT).
    jwt_secret: str = "change-me"
    # Fernet key that encrypts the copy of each generated password, so the admin can resend it.
    password_key: str = ""

    # Public site address, used in the WhatsApp message.
    public_url: str = "http://localhost:5173"

    # "production" disables /api/docs and enables secure cookies.
    environment: str = "development"

    @model_validator(mode="after")
    def _require_secrets_in_production(self) -> Settings:
        if self.is_production:
            missing = [
                name
                for name, ok in (
                    ("JWT_SECRET", len(self.jwt_secret) >= 32 and self.jwt_secret != "change-me"),
                    ("PASSWORD_KEY", bool(self.password_key)),
                    ("ADMIN_PASSWORD_HASH", bool(self.admin_password_hash)),
                )
                if not ok
            ]
            if missing:
                raise ValueError(f"Missing or weak settings in production: {', '.join(missing)}")
        return self

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def sqlalchemy_url(self) -> str:
        """Normalize plain postgres:// URLs (as given by Neon/Vercel) to the psycopg 3 driver."""
        url = self.database_url
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url[len(prefix) :]
        return url


@lru_cache
def get_settings() -> Settings:
    return Settings()
