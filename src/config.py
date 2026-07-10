"""앱 전역 설정 — pydantic-settings 기반, .env 자동 로드."""
from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App
    app_env: Literal["development", "production"] = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_secret_key: str = "changeme-random-32-chars"

    # Google Gemini
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    gemini_temperature: float = 0.7
    gemini_max_output_tokens: int = 8192

    # Naver (추후 게시용)
    naver_username: str = ""
    naver_password: str = ""
    naver_blog_id: str = ""

    # Database
    database_url: str = "sqlite+aiosqlite:///./data/auto_blog.db"

    # Images
    image_upload_dir: Path = Path("./data/images")
    image_max_size_mb: int = 10
    image_allowed_ext: str = "jpg,jpeg,png,webp"

    # Scheduler
    scheduler_timezone: str = "Asia/Seoul"
    auto_publish: bool = False

    # CORS
    cors_origins: list[str] = Field(default=["http://localhost:8000"])

    @property
    def is_dev(self) -> bool:
        return self.app_env == "development"

    @property
    def allowed_image_extensions(self) -> set[str]:
        return {e.strip().lower() for e in self.image_allowed_ext.split(",") if e.strip()}


settings = Settings()
