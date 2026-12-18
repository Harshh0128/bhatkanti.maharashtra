"""Application settings loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    """Typed application settings."""

    model_config = SettingsConfigDict(
        env_file=(str(REPO_ROOT / ".env"), str(BACKEND_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "भटकंती"
    app_env: str = "development"
    debug: bool = False

    database_url: str = f"sqlite:///{(BACKEND_DIR / 'mahaexplore.db').as_posix()}"

    secret_key: str = "dev-only-change-this-secret-key-before-production-use-64-chars"
    access_token_expire_minutes: int = 1440
    algorithm: str = "HS256"

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    auth_rate_limit_per_minute: int = 20

    data_dir: Path = REPO_ROOT / "data"

    @field_validator("database_url", mode="before")
    @classmethod
    def resolve_sqlite_relative_path(cls, v: str) -> str:
        """Resolve relative sqlite:///./file.db paths relative to backend dir."""
        if isinstance(v, str) and v.startswith("sqlite:///./"):
            rel = v.removeprefix("sqlite:///./")
            return f"sqlite:///{(BACKEND_DIR / rel).as_posix()}"
        return v

    @property
    def cors_origin_list(self) -> List[str]:
        """Return configured CORS origins as a list."""
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def geojson_dir(self) -> Path:
        return self.data_dir / "geojson"

    @property
    def talukas_geojson_dir(self) -> Path:
        return self.geojson_dir / "talukas"

    @property
    def sources_dir(self) -> Path:
        return self.data_dir / "sources"


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
