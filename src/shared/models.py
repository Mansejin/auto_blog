"""SQLite 테이블 — Pydantic 모델을 JSON으로 저장."""
from __future__ import annotations

from datetime import datetime

from sqlmodel import Field, SQLModel


class JobRecord(SQLModel, table=True):
    __tablename__ = "content_jobs"

    id: str = Field(primary_key=True)
    created_at: datetime
    payload: str


class DraftRecord(SQLModel, table=True):
    __tablename__ = "post_drafts"

    id: str = Field(primary_key=True)
    job_id: str = Field(index=True)
    created_at: datetime
    payload: str


class ImageRecord(SQLModel, table=True):
    __tablename__ = "image_assets"

    id: str = Field(primary_key=True)
    job_id: str = Field(index=True)
    sort_order: int = 0
    payload: str


class PublishRecord(SQLModel, table=True):
    __tablename__ = "publish_results"

    id: str = Field(primary_key=True)
    job_id: str = Field(index=True)
    payload: str
