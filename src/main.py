"""auto_blog FastAPI 엔트리포인트.

실행:
  uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from src.api.routes import api, media_router
from src.config import settings
from src.orchestrator.service import orchestrator
from src.shared.schemas import ContentJobCreate
from src.shared.store import init_db, store

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)
TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Path(settings.image_upload_dir).mkdir(parents=True, exist_ok=True)
    Path("data").mkdir(exist_ok=True)
    init_db()
    yield


app = FastAPI(
    title="auto_blog",
    description="네이버 플레이스 리뷰 블로그 자동화 — Gemini + 방문 사진",
    version="0.2.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api)
app.include_router(media_router)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", response_class=HTMLResponse)
async def home(request: Request) -> HTMLResponse:
    jobs = store.list_jobs()
    return templates.TemplateResponse(
        request,
        "index.html",
        {"jobs": jobs, "gemini_ready": bool(settings.gemini_api_key)},
    )


@app.post("/ui/jobs")
async def ui_create_job(
    product_name: str = Form(...),
    keyword: str = Form(""),
    product_category: str = Form(""),
    extra_notes: str = Form(""),
    target_url: str = Form(""),
) -> RedirectResponse:
    job = orchestrator.create_job(
        ContentJobCreate(
            product_name=product_name,
            keyword=keyword,
            product_category=product_category,
            extra_notes=extra_notes,
            target_url=target_url,
        )
    )
    return RedirectResponse(url=f"/jobs/{job.id}", status_code=303)


@app.get("/jobs/{job_id}", response_class=HTMLResponse)
async def job_detail(request: Request, job_id: str) -> HTMLResponse:
    job = store.get_job(job_id)
    if not job:
        return HTMLResponse("잡을 찾을 수 없습니다.", status_code=404)
    images = store.list_images_by_job(job_id)
    draft = store.get_draft_by_job(job_id)
    return templates.TemplateResponse(
        request,
        "job.html",
        {
            "job": job,
            "images": images,
            "draft": draft,
            "gemini_ready": bool(settings.gemini_api_key),
        },
    )


def cli() -> None:
    import uvicorn

    uvicorn.run(
        "src.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.is_dev,
    )


if __name__ == "__main__":
    cli()
