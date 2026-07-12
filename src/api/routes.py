"""FastAPI 라우터 모음."""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, PlainTextResponse

from src.ai_writer.service import gemini_writer
from src.config import settings
from src.image_pipeline.service import image_pipeline
from src.naver_publisher.service import naver_publisher
from src.orchestrator.service import orchestrator
from src.shared.schemas import (
    APIResponse,
    ContentJobCreate,
    DraftReviewUpdate,
    DraftUpdate,
    GenerateRequest,
    JobStatus,
    ReviewDecision,
    build_markdown_from_draft,
    now_kst,
)
from src.shared.store import store
from src.topic_engine.service import TopicEngineService

api = APIRouter(prefix="/api")
topic_engine = TopicEngineService()


@api.get("/health")
async def health() -> dict:
    from src.config import settings

    return {
        "status": "ok",
        "service": "auto-blog",
        "gemini_configured": bool(settings.gemini_api_key),
        "gemini_model": settings.gemini_model,
        "naver_blog_crawl_enabled": settings.naver_blog_crawl_enabled,
    }


# ────────── Research ──────────


@api.get("/research/blogs", response_model=APIResponse)
async def research_blogs(keyword: str, count: int | None = None) -> APIResponse:
    """네이버 블로그 키워드 검색 (리서치 전용)."""
    if not keyword.strip():
        raise HTTPException(400, "keyword가 필요합니다.")
    try:
        posts = await topic_engine.search_blogs(keyword, count=count)
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc
    except Exception as exc:
        raise HTTPException(500, f"블로그 리서치 실패: {exc}") from exc

    return APIResponse(
        message=f"'{keyword}' 검색 결과 {len(posts)}건",
        data={"keyword": keyword, "posts": [p.model_dump(mode="json") for p in posts]},
    )


# ────────── Jobs ──────────


@api.post("/jobs", response_model=APIResponse)
async def create_job(payload: ContentJobCreate) -> APIResponse:
    job = orchestrator.create_job(payload)
    return APIResponse(message="잡이 생성되었습니다.", data=job.model_dump(mode="json"))


@api.get("/jobs", response_model=APIResponse)
async def list_jobs() -> APIResponse:
    jobs = [j.model_dump(mode="json") for j in store.list_jobs()]
    return APIResponse(data=jobs)


@api.get("/jobs/{job_id}", response_model=APIResponse)
async def get_job(job_id: str) -> APIResponse:
    job = store.get_job(job_id)
    if not job:
        raise HTTPException(404, "잡을 찾을 수 없습니다.")
    images = [i.model_dump(mode="json") for i in store.list_images_by_job(job_id)]
    draft = store.get_draft_by_job(job_id)
    return APIResponse(
        data={
            "job": job.model_dump(mode="json"),
            "images": images,
            "draft": draft.model_dump(mode="json") if draft else None,
        }
    )


# ────────── Images ──────────


@api.post("/jobs/{job_id}/images", response_model=APIResponse)
async def upload_images(
    job_id: str,
    files: list[UploadFile] = File(...),
) -> APIResponse:
    job = store.get_job(job_id)
    if not job:
        raise HTTPException(404, "잡을 찾을 수 없습니다.")

    existing = store.list_images_by_job(job_id)
    saved = []
    errors = []
    for idx, file in enumerate(files):
        try:
            asset = await image_pipeline.save_upload(
                job_id=job_id,
                file=file,
                sort_order=len(existing) + idx,
            )
            if settings.gemini_api_key and settings.gemini_generate_alt_on_upload:
                try:
                    alt, caption = await gemini_writer.generate_image_metadata(
                        asset,
                        place_name=job.product_name,
                        place_category=job.product_category,
                        keyword=job.keyword,
                    )
                    asset.alt_text = alt
                    asset.caption = caption
                except Exception:
                    pass  # ALT 실패해도 업로드는 성공
            store.save_image(asset)
            job.image_asset_ids.append(asset.id)
            saved.append(asset.model_dump(mode="json"))
        except ValueError as exc:
            errors.append({"filename": file.filename, "error": str(exc)})

    store.save_job(job)
    return APIResponse(
        success=len(saved) > 0,
        message=f"{len(saved)}장 업로드 완료" + (f", 실패 {len(errors)}" if errors else ""),
        data={"images": saved, "errors": errors},
    )


@api.delete("/images/{image_id}", response_model=APIResponse)
async def delete_image(image_id: str) -> APIResponse:
    asset = store.get_image(image_id)
    if not asset:
        raise HTTPException(404, "이미지를 찾을 수 없습니다.")
    image_pipeline.delete_asset_file(asset)
    store.delete_image(image_id)
    job = store.get_job(asset.job_id)
    if job and image_id in job.image_asset_ids:
        job.image_asset_ids = [i for i in job.image_asset_ids if i != image_id]
        store.save_job(job)
    return APIResponse(message="이미지가 삭제되었습니다.")


# ────────── Generate (Gemini) ──────────


@api.post("/generate", response_model=APIResponse)
async def generate_draft(payload: GenerateRequest) -> APIResponse:
    try:
        draft = await orchestrator.generate_draft(
            payload.job_id, regenerate=payload.regenerate
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc
    except Exception as exc:
        raise HTTPException(500, f"원고 생성 실패: {exc}") from exc

    return APIResponse(message="원고가 생성되었습니다.", data=draft.model_dump(mode="json"))


@api.get("/drafts/{draft_id}", response_model=APIResponse)
async def get_draft(draft_id: str) -> APIResponse:
    draft = store.get_draft(draft_id)
    if not draft:
        raise HTTPException(404, "초안을 찾을 수 없습니다.")
    return APIResponse(data=draft.model_dump(mode="json"))


@api.get("/drafts/{draft_id}/export.md")
async def export_markdown(draft_id: str) -> PlainTextResponse:
    draft = store.get_draft(draft_id)
    if not draft:
        raise HTTPException(404, "초안을 찾을 수 없습니다.")
    md = naver_publisher.export_markdown(draft)
    return PlainTextResponse(
        md,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{draft_id}.md"'},
    )


@api.patch("/drafts/{draft_id}", response_model=APIResponse)
async def update_draft(draft_id: str, payload: DraftUpdate) -> APIResponse:
    draft = store.get_draft(draft_id)
    if not draft:
        raise HTTPException(404, "초안을 찾을 수 없습니다.")

    if payload.title is not None:
        draft.title = payload.title.strip()
    if payload.meta_description is not None:
        draft.meta_description = payload.meta_description.strip()
    if payload.tags is not None:
        draft.tags = [t.strip() for t in payload.tags if t.strip()]
    if payload.sections is not None:
        draft.sections = payload.sections

    draft.full_markdown = build_markdown_from_draft(draft.title, draft.sections)
    draft.review_decision = ReviewDecision.EDIT_REQUESTED
    store.save_draft(draft)

    return APIResponse(message="초안이 저장되었습니다.", data=draft.model_dump(mode="json"))


@api.get("/drafts/{draft_id}/export.txt")
async def export_plain_text(draft_id: str) -> PlainTextResponse:
    draft = store.get_draft(draft_id)
    if not draft:
        raise HTTPException(404, "초안을 찾을 수 없습니다.")
    text = naver_publisher.export_plain_text(draft)
    return PlainTextResponse(
        text,
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="draft-{draft_id[:8]}.txt"'},
    )


@api.post("/drafts/{draft_id}/review", response_model=APIResponse)
async def review_draft(draft_id: str, payload: DraftReviewUpdate) -> APIResponse:
    draft = store.get_draft(draft_id)
    if not draft:
        raise HTTPException(404, "초안을 찾을 수 없습니다.")
    draft.review_decision = payload.decision
    draft.reviewer_note = payload.note
    store.save_draft(draft)

    job = store.get_job(draft.job_id)
    if job:
        if payload.decision == ReviewDecision.APPROVED:
            job.status = JobStatus.APPROVED
            job.updated_at = now_kst()
            store.save_job(job)

    return APIResponse(message="리뷰가 반영되었습니다.", data=draft.model_dump(mode="json"))


# ────────── Media (로컬 파일 서빙) ──────────


media_router = APIRouter()


@media_router.get("/media/{job_id}/{filename}")
async def serve_media(job_id: str, filename: str) -> FileResponse:
    from src.config import settings

    path = Path(settings.image_upload_dir) / job_id / filename
    if not path.exists():
        raise HTTPException(404, "파일을 찾을 수 없습니다.")
    return FileResponse(path)
