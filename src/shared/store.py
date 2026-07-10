"""SQLite 영속 저장소 — 잡/초안/이미지를 DB에 저장."""
from __future__ import annotations

from pathlib import Path

from sqlmodel import Session, SQLModel, create_engine, select

from src.config import settings
from src.shared.models import DraftRecord, ImageRecord, JobRecord, PublishRecord
from src.shared.schemas import ContentJob, ImageAsset, PostDraft, PublishResult

_sync_url = settings.database_url.replace("sqlite+aiosqlite", "sqlite")
engine = create_engine(_sync_url, echo=settings.is_dev)


def init_db() -> None:
    Path = __import__("pathlib").Path
    db_path = _sync_url.split("///", 1)[-1]
    if db_path.startswith("./"):
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    SQLModel.metadata.create_all(engine)


class Store:
    def _session(self) -> Session:
        return Session(engine)

    # Jobs
    def save_job(self, job: ContentJob) -> ContentJob:
        record = JobRecord(
            id=job.id,
            created_at=job.created_at,
            payload=job.model_dump_json(),
        )
        with self._session() as session:
            session.merge(record)
            session.commit()
        return job

    def get_job(self, job_id: str) -> ContentJob | None:
        with self._session() as session:
            row = session.get(JobRecord, job_id)
            if not row:
                return None
            return ContentJob.model_validate_json(row.payload)

    def list_jobs(self) -> list[ContentJob]:
        with self._session() as session:
            rows = session.exec(select(JobRecord).order_by(JobRecord.created_at.desc())).all()
            return [ContentJob.model_validate_json(r.payload) for r in rows]

    # Drafts
    def save_draft(self, draft: PostDraft) -> PostDraft:
        record = DraftRecord(
            id=draft.id,
            job_id=draft.job_id,
            created_at=draft.created_at,
            payload=draft.model_dump_json(),
        )
        with self._session() as session:
            session.merge(record)
            session.commit()
        return draft

    def get_draft(self, draft_id: str) -> PostDraft | None:
        with self._session() as session:
            row = session.get(DraftRecord, draft_id)
            if not row:
                return None
            return PostDraft.model_validate_json(row.payload)

    def get_draft_by_job(self, job_id: str) -> PostDraft | None:
        with self._session() as session:
            row = session.exec(
                select(DraftRecord)
                .where(DraftRecord.job_id == job_id)
                .order_by(DraftRecord.created_at.desc())
            ).first()
            if not row:
                return None
            return PostDraft.model_validate_json(row.payload)

    def delete_drafts_for_job(self, job_id: str, except_id: str | None = None) -> None:
        with self._session() as session:
            rows = session.exec(select(DraftRecord).where(DraftRecord.job_id == job_id)).all()
            for row in rows:
                if except_id and row.id == except_id:
                    continue
                session.delete(row)
            session.commit()

    # Images
    def save_image(self, asset: ImageAsset) -> ImageAsset:
        record = ImageRecord(
            id=asset.id,
            job_id=asset.job_id,
            sort_order=asset.sort_order,
            payload=asset.model_dump_json(),
        )
        with self._session() as session:
            session.merge(record)
            session.commit()
        return asset

    def get_image(self, image_id: str) -> ImageAsset | None:
        with self._session() as session:
            row = session.get(ImageRecord, image_id)
            if not row:
                return None
            return ImageAsset.model_validate_json(row.payload)

    def list_images_by_job(self, job_id: str) -> list[ImageAsset]:
        with self._session() as session:
            rows = session.exec(
                select(ImageRecord)
                .where(ImageRecord.job_id == job_id)
                .order_by(ImageRecord.sort_order)
            ).all()
            return [ImageAsset.model_validate_json(r.payload) for r in rows]

    def delete_image(self, image_id: str) -> bool:
        with self._session() as session:
            row = session.get(ImageRecord, image_id)
            if not row:
                return False
            session.delete(row)
            session.commit()
            return True

    # Publish
    def save_publish(self, result: PublishResult) -> PublishResult:
        record = PublishRecord(id=result.id, job_id=result.job_id, payload=result.model_dump_json())
        with self._session() as session:
            session.merge(record)
            session.commit()
        return result


store = Store()
