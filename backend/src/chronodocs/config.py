from functools import lru_cache
from pathlib import Path
from urllib.parse import quote_plus

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url


_BACKEND_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_BACKEND_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = Field(default="")
    migration_database_url: str = Field(default="")
    auth_database_url: str = Field(default="")
    app_database_url: str = Field(default="")
    worker_database_url: str = Field(default="")

    db_auth_password: str = Field(default="chronodocs_auth_dev_password")
    db_app_password: str = Field(default="chronodocs_app_dev_password")
    db_worker_password: str = Field(default="chronodocs_worker_dev_password")

    invite_code_pepper: str = Field(
        default="dev-only-change-me-invite-code-pepper-32bytes",
        min_length=32,
    )

    @model_validator(mode="after")
    def _populate_role_urls(self) -> "DatabaseSettings":
        base_url_str = self.migration_database_url or self.database_url
        if not base_url_str:
            raise ValueError("MIGRATION_DATABASE_URL or DATABASE_URL must be configured")

        self.migration_database_url = base_url_str
        parsed = make_url(base_url_str)

        def _for_role(role: str, password: str) -> str:
            return parsed.set(username=role, password=password).render_as_string(
                hide_password=False
            )

        if not self.auth_database_url:
            self.auth_database_url = _for_role("chronodocs_auth", self.db_auth_password)
        if not self.app_database_url:
            self.app_database_url = _for_role("chronodocs_app", self.db_app_password)
        if not self.worker_database_url:
            self.worker_database_url = _for_role("chronodocs_worker", self.db_worker_password)

        return self


@lru_cache(maxsize=1)
def get_db_settings() -> DatabaseSettings:
    return DatabaseSettings()


class AuthSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_BACKEND_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    api_base_url: str = Field(default="http://localhost:8000")
    frontend_url: str = Field(default="http://localhost:5173")

    session_secret_key: str = Field(default="dev-only-change-me-session-secret-key")
    token_encryption_key: str = Field(default="")

    cookie_secure: bool = Field(default=False)
    session_cookie_name: str = Field(default="chronodocs_session")
    session_ttl_days: int = Field(default=14, ge=1)

    github_client_id: str = Field(default="")
    github_client_secret: str = Field(default="")

    google_client_id: str = Field(default="")
    google_client_secret: str = Field(default="")


@lru_cache(maxsize=1)
def get_auth_settings() -> AuthSettings:
    return AuthSettings()
