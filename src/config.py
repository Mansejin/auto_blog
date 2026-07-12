"""앱 전역 설정 — pydantic-settings 기반, .env 자동 로드."""
from __future__ import annotations

from pathlib import Path
from typing import Literal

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
    gemini_model: str = "gemini-2.5-flash"
    gemini_temperature: float = 0.7
    gemini_max_output_tokens: int = 8192
    gemini_generate_alt_on_upload: bool = True

    # Naver (추후 게시용)
    naver_username: str = ""
    naver_password: str = ""
    naver_blog_id: str = ""

    # Naver 블로그 리서치 (ToS 위험: 소량·비상업적 용도만)
    naver_blog_crawl_enabled: bool = True
    naver_blog_crawl_max_results: int = 8
    naver_blog_crawl_read_top_n: int = 3
    naver_blog_crawl_request_delay: float = 0.5
    naver_blog_crawl_timeout: float = 15.0
    naver_blog_crawl_content_preview_len: int = 400

    # Database
    database_url: str = "sqlite+aiosqlite:///./data/auto_blog.db"

    # Images
    image_upload_dir: Path = Path("./data/images")
    image_max_size_mb: int = 10
    image_allowed_ext: str = "jpg,jpeg,png,webp"

    # Scheduler
    scheduler_timezone: str = "Asia/Seoul"
    auto_publish: bool = False

    # CORS — .env 에서 쉼표 구분 (예: http://localhost:8000,http://127.0.0.1:8000)
    cors_origins: str = "http://localhost:8000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def is_dev(self) -> bool:
        return self.app_env == "development"

    @property
    def allowed_image_extensions(self) -> set[str]:
        return {e.strip().lower() for e in self.image_allowed_ext.split(",") if e.strip()}


settings = Settings()
