"""공유 Pydantic 스키마 — 모든 모듈이 이 계약(contract)에 의존합니다."""
from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


def new_id() -> str:
    return str(uuid.uuid4())


def now_kst() -> datetime:
    from zoneinfo import ZoneInfo

    return datetime.now(tz=ZoneInfo("Asia/Seoul"))


class JobStatus(StrEnum):
    PENDING = "pending"
    RESEARCHING = "researching"
    DRAFTING = "drafting"
    REVIEWING = "reviewing"
    APPROVED = "approved"
    PUBLISHING = "publishing"
    DONE = "done"
    FAILED = "failed"


class PublishPlatform(StrEnum):
    NAVER = "naver"


class ReviewDecision(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EDIT_REQUESTED = "edit_requested"


class NaverBlogSnippet(BaseModel):
    """네이버 블로그 검색·원문 리서치 결과 1건."""

    url: str
    mobile_url: str = ""
    author: str = ""
    title: str = ""
    snippet: str = ""
    content_preview: str = ""


class KeywordResearch(BaseModel):
    keyword: str
    search_volume_estimate: int | None = None
    competition: str | None = None
    related_keywords: list[str] = []
    naver_datalab_trend: list[float] = []
    suggested_title: str | None = None
    competitor_posts: list[NaverBlogSnippet] = []
    meta: dict[str, Any] = {}


class ContentJob(BaseModel):
    id: str = Field(default_factory=new_id)
    created_at: datetime = Field(default_factory=now_kst)
    updated_at: datetime = Field(default_factory=now_kst)

    status: JobStatus = JobStatus.PENDING
    platform: PublishPlatform = PublishPlatform.NAVER

    keyword: str = ""
    product_name: str  # 장소명 (카페·맛집·공원 등)
    product_category: str = ""  # 예: 카페, 맛집, 공원
    target_url: str = ""
    extra_notes: str = ""  # 사용자가 추가한 실사용 메모

    keyword_research: KeywordResearch | None = None
    draft_id: str | None = None
    image_asset_ids: list[str] = []
    publish_result_id: str | None = None

    error: str | None = None


class ContentJobCreate(BaseModel):
    product_name: str
    keyword: str = ""
    product_category: str = ""
    target_url: str = ""
    extra_notes: str = ""
    platform: PublishPlatform = PublishPlatform.NAVER


class DraftSection(BaseModel):
    heading: str
    body: str
    image_asset_ids: list[str] = []  # 섹션에 배치할 사진


class PostDraft(BaseModel):
    id: str = Field(default_factory=new_id)
    job_id: str
    created_at: datetime = Field(default_factory=now_kst)

    title: str
    meta_description: str = ""
    sections: list[DraftSection] = []
    full_markdown: str = ""

    focus_keyword: str = ""
    tags: list[str] = []
    category: str = ""

    # Gemini가 이미지에서 읽은 요약 (디버그/검토용)
    image_observations: str = ""

    review_decision: ReviewDecision = ReviewDecision.PENDING
    reviewer_note: str = ""
    raw_llm_output: str = ""


class DraftReviewUpdate(BaseModel):
    decision: ReviewDecision
    note: str = ""


class DraftUpdate(BaseModel):
    """초안 수동 편집."""

    title: str | None = None
    meta_description: str | None = None
    tags: list[str] | None = None
    sections: list[DraftSection] | None = None


def build_markdown_from_draft(title: str, sections: list[DraftSection]) -> str:
    lines = [f"# {title}", ""]
    for section in sections:
        lines.append(f"## {section.heading}")
        lines.append("")
        lines.append(section.body)
        lines.append("")
    return "\n".join(lines).strip() + "\n"


class ImageAsset(BaseModel):
    """사용자가 직접 촬영한 플레이스 방문 사진."""

    id: str = Field(default_factory=new_id)
    job_id: str
    uploaded_at: datetime = Field(default_factory=now_kst)

    original_filename: str
    stored_path: str
    public_url: str = ""

    width: int = 0
    height: int = 0
    size_bytes: int = 0
    format: str = ""

    exif_stripped: bool = False
    compressed: bool = False

    alt_text: str = ""
    caption: str = ""
    sort_order: int = 0


class PublishResult(BaseModel):
    id: str = Field(default_factory=new_id)
    job_id: str
    draft_id: str
    published_at: datetime = Field(default_factory=now_kst)

    platform: PublishPlatform
    post_url: str = ""
    post_id: str = ""

    success: bool = False
    error: str | None = None


class GenerateRequest(BaseModel):
    """이미지 기반 원고 생성 요청."""

    job_id: str
    regenerate: bool = False


class APIResponse(BaseModel):
    success: bool = True
    message: str = ""
    data: Any = None


class PaginatedResponse(BaseModel):
    items: list[Any]
    total: int
    page: int
    page_size: int
