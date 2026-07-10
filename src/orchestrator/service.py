"""오케스트레이터 — 이미지 업로드 잡 → (선택) 키워드 조사 → Gemini 원고 생성."""
from __future__ import annotations

import logging

from src.ai_writer.service import gemini_writer
from src.shared.schemas import ContentJob, ContentJobCreate, JobStatus, PostDraft, now_kst
from src.shared.store import store
from src.topic_engine.service import TopicEngineService

logger = logging.getLogger(__name__)
topic_engine = TopicEngineService()


class Orchestrator:
    def create_job(self, payload: ContentJobCreate) -> ContentJob:
        job = ContentJob(
            product_name=payload.product_name,
            keyword=payload.keyword or payload.product_name,
            product_category=payload.product_category,
            target_url=payload.target_url,
            extra_notes=payload.extra_notes,
            platform=payload.platform,
        )
        return store.save_job(job)

    async def generate_draft(self, job_id: str, *, regenerate: bool = False) -> PostDraft:
        job = store.get_job(job_id)
        if not job:
            raise ValueError(f"잡을 찾을 수 없습니다: {job_id}")

        images = store.list_images_by_job(job_id)
        if not images:
            raise ValueError("제품 사진을 먼저 업로드하세요.")

        if job.draft_id and not regenerate:
            existing = store.get_draft(job.draft_id)
            if existing:
                return existing

        try:
            job.status = JobStatus.RESEARCHING
            job.updated_at = now_kst()
            store.save_job(job)

            research = await topic_engine.research_keyword(job.keyword, job.product_name)
            job.keyword_research = research

            job.status = JobStatus.DRAFTING
            job.updated_at = now_kst()
            store.save_job(job)

            draft = await gemini_writer.write_review(job, images, research)
            store.delete_drafts_for_job(job_id, except_id=draft.id)
            store.save_draft(draft)

            job.draft_id = draft.id
            job.image_asset_ids = [img.id for img in images]
            job.status = JobStatus.REVIEWING
            job.error = None
            job.updated_at = now_kst()
            store.save_job(job)
            return draft
        except Exception as exc:
            logger.exception("원고 생성 실패 job=%s", job_id)
            job.status = JobStatus.FAILED
            job.error = str(exc)
            job.updated_at = now_kst()
            store.save_job(job)
            raise


orchestrator = Orchestrator()
