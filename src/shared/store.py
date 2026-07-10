"""인메모리 저장소 — MVP용. 추후 SQLModel DB로 교체."""
from __future__ import annotations

from src.shared.schemas import ContentJob, ImageAsset, PostDraft, PublishResult

_jobs: dict[str, ContentJob] = {}
_drafts: dict[str, PostDraft] = {}
_images: dict[str, ImageAsset] = {}
_publishes: dict[str, PublishResult] = {}


class Store:
    # Jobs
    def save_job(self, job: ContentJob) -> ContentJob:
        _jobs[job.id] = job
        return job

    def get_job(self, job_id: str) -> ContentJob | None:
        return _jobs.get(job_id)

    def list_jobs(self) -> list[ContentJob]:
        return sorted(_jobs.values(), key=lambda j: j.created_at, reverse=True)

    # Drafts
    def save_draft(self, draft: PostDraft) -> PostDraft:
        _drafts[draft.id] = draft
        return draft

    def get_draft(self, draft_id: str) -> PostDraft | None:
        return _drafts.get(draft_id)

    def get_draft_by_job(self, job_id: str) -> PostDraft | None:
        for d in _drafts.values():
            if d.job_id == job_id:
                return d
        return None

    # Images
    def save_image(self, asset: ImageAsset) -> ImageAsset:
        _images[asset.id] = asset
        return asset

    def get_image(self, image_id: str) -> ImageAsset | None:
        return _images.get(image_id)

    def list_images_by_job(self, job_id: str) -> list[ImageAsset]:
        items = [i for i in _images.values() if i.job_id == job_id]
        return sorted(items, key=lambda i: i.sort_order)

    def delete_image(self, image_id: str) -> bool:
        return _images.pop(image_id, None) is not None

    # Publish
    def save_publish(self, result: PublishResult) -> PublishResult:
        _publishes[result.id] = result
        return result


store = Store()
