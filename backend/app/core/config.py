"""Backend settings loaded exclusively from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Email Generator API"
    app_environment: Literal["development", "testing", "production"] = "development"
    debug: bool = True

    database_url: str = "sqlite:///./email_generator_local.db"
    jwt_secret_key: str = Field(
        default="change-this-secret-before-running-the-application",
        validation_alias=AliasChoices("JWT_SECRET_KEY", "SECRET_KEY"),
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    cors_origins: str = "http://localhost:5173,http://localhost:3000"
    credential_encryption_key: str = Field(
        default="",
        validation_alias=AliasChoices(
            "CREDENTIAL_ENCRYPTION_KEY",
            "ENCRYPTION_KEY",
        ),
    )
    rate_limit_requests: int = 60
    rate_limit_window_seconds: int = 60
    login_rate_limit_requests: int = 20
    login_rate_limit_window_seconds: int = 300
    backup_directory: str = "./backups"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        populate_by_name=True,
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def sqlalchemy_database_url(self) -> str:
        if self.database_url.startswith("postgres://"):
            return self.database_url.replace(
                "postgres://", "postgresql+psycopg://", 1
            )
        if self.database_url.startswith("postgresql://"):
            return self.database_url.replace(
                "postgresql://", "postgresql+psycopg://", 1
            )
        return self.database_url

    def validate_release_configuration(self) -> None:
        if self.app_environment != "production":
            return
        if len(self.jwt_secret_key) < 32 or "replace-with" in self.jwt_secret_key:
            raise RuntimeError(
                "Production JWT_SECRET_KEY must be a unique secret of at least 32 characters"
            )
        if len(self.credential_encryption_key) < 32 or "replace-with" in self.credential_encryption_key:
            raise RuntimeError(
                "Production CREDENTIAL_ENCRYPTION_KEY must be a unique secret of at least 32 characters"
            )
        if not self.sqlalchemy_database_url.startswith("postgresql+psycopg://"):
            raise RuntimeError(
                "Production DATABASE_URL must use PostgreSQL"
            )
        if "*" in self.cors_origin_list:
            raise RuntimeError("Production CORS_ORIGINS must not contain '*'")


@lru_cache
def get_settings() -> Settings:
    return Settings()
