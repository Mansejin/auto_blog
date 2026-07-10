"""네이버 블로그 게시 — 스텁.

실제 자동화는 네이버 이용약관·봇 탐지 위험이 있어 MVP에서는 초안 내보내기만 지원합니다.
"""
from __future__ import annotations

from src.shared.schemas import ImageAsset, PostDraft, PublishPlatform, PublishResult


class NaverPublisherService:
    async def publish(
        self,
        draft: PostDraft,
        images: list[ImageAsset] | None = None,
        *,
        dry_run: bool = True,
    ) -> PublishResult:
        _ = images
        if dry_run:
            return PublishResult(
                job_id=draft.job_id,
                draft_id=draft.id,
                platform=PublishPlatform.NAVER,
                success=True,
                post_url="",
                post_id="dry-run",
                error=None,
            )
        raise NotImplementedError(
            "실게시 자동화는 아직 구현되지 않았습니다. "
            "리뷰 UI에서 마크다운/본문을 복사해 네이버 에디터에 붙여넣으세요."
        )

    def export_markdown(self, draft: PostDraft) -> str:
        if draft.full_markdown:
            return draft.full_markdown
        lines = [f"# {draft.title}", ""]
        for section in draft.sections:
            lines.append(f"## {section.heading}")
            lines.append("")
            lines.append(section.body)
            lines.append("")
        return "\n".join(lines)


naver_publisher = NaverPublisherService()
