"""Application configuration backed by Pydantic Settings."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app import __version__

# This file lives at <repo>/backend/app/config.py. The processed-data directory
# is <repo>/data/processed. We resolve it relative to this file so the backend
# never relies on a hardcoded absolute path.
_THIS_FILE = Path(__file__).resolve()
_REPO_ROOT = _THIS_FILE.parents[2]
_DEFAULT_DATA_DIR = _REPO_ROOT / "data" / "processed"


class Settings(BaseSettings):
    """Runtime settings; values can be overridden via environment variables."""

    model_config = SettingsConfigDict(
        env_prefix="ATLAS_",
        env_file=None,
        case_sensitive=False,
    )

    data_dir: Path = _DEFAULT_DATA_DIR
    app_version: str = __version__
    debug: bool = False
    allowed_origins: list[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
    ]

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def _split_allowed_origins(cls, value: object) -> object:
        """Parse ``ATLAS_ALLOWED_ORIGINS`` from a comma-separated env string."""
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            return [item.strip() for item in stripped.split(",") if item.strip()]
        return value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a process-wide cached :class:`Settings` instance."""
    return Settings()
