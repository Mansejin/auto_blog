"""Google Gemini 기반 플레이스 리뷰 원고 작성기."""
from __future__ import annotations

import json
import logging
import mimetypes
import re
from pathlib import Path

from src.ai_writer.prompts import IMAGE_ALT_SYSTEM_PROMPT, PLACE_REVIEW_SYSTEM_PROMPT
from src.config import settings
from src.shared.schemas import (
    ContentJob,
    DraftSection,
    ImageAsset,
    KeywordResearch,
    PostDraft,
)

logger = logging.getLogger(__name__)


class GeminiWriterService:
    """Gemini 멀티모달로 플레이스 리뷰 원고·이미지 메타를 생성합니다."""

    def __init__(self) -> None:
        self._client = None

    def _get_client(self):
        if self._client is None:
            if not settings.gemini_api_key:
                raise RuntimeError(
                    "GEMINI_API_KEY가 설정되지 않았습니다. .env 파일을 확인하세요."
                )
            from google import genai

            self._client = genai.Client(api_key=settings.gemini_api_key)
        return self._client

    async def generate_image_metadata(
        self,
        asset: ImageAsset,
        place_name: str,
        place_category: str = "",
        keyword: str = "",
    ) -> tuple[str, str]:
        """사진 1장에 대한 alt_text·caption 생성."""
        path = Path(asset.stored_path)
        if not path.exists():
            return asset.alt_text, asset.caption

        client = self._get_client()
        from google.genai import types

        mime = mimetypes.guess_type(path.name)[0] or "image/jpeg"
        prompt = f"""장소명: {place_name}
유형: {place_category or "플레이스"}
검색 키워드: {keyword or place_name}
사진 번호: {asset.sort_order + 1}

이 플레이스 방문 사진의 alt_text와 caption을 작성하세요."""

        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=[
                types.Part.from_text(text=prompt),
                types.Part.from_bytes(data=path.read_bytes(), mime_type=mime),
            ],
            config=types.GenerateContentConfig(
                system_instruction=IMAGE_ALT_SYSTEM_PROMPT,
                temperature=0.4,
                max_output_tokens=512,
                response_mime_type="application/json",
            ),
        )
        parsed = self._parse_json(response.text or "")
        alt = str(parsed.get("alt_text", "")).strip()
        caption = str(parsed.get("caption", "")).strip()
        if not alt:
            alt = f"{place_name} 방문 사진"
        return alt[:120], caption[:200]

    async def write_review(
        self,
        job: ContentJob,
        images: list[ImageAsset],
        research: KeywordResearch | None = None,
    ) -> PostDraft:
        """방문 사진 + 메타로 플레이스 리뷰 초안 생성."""
        if not images:
            raise ValueError("원고 생성에는 최소 1장의 방문 사진이 필요합니다.")

        client = self._get_client()
        from google.genai import types

        parts: list = [types.Part.from_text(text=self._build_user_prompt(job, research, images))]

        for idx, asset in enumerate(images, start=1):
            path = Path(asset.stored_path)
            if not path.exists():
                logger.warning("이미지 파일 없음: %s", path)
                continue
            mime = mimetypes.guess_type(path.name)[0] or "image/jpeg"
            label = asset.alt_text or asset.original_filename
            parts.append(types.Part.from_text(text=f"[사진 {idx}] {label}"))
            parts.append(types.Part.from_bytes(data=path.read_bytes(), mime_type=mime))

        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=parts,
            config=types.GenerateContentConfig(
                system_instruction=PLACE_REVIEW_SYSTEM_PROMPT,
                temperature=settings.gemini_temperature,
                max_output_tokens=settings.gemini_max_output_tokens,
                response_mime_type="application/json",
            ),
        )

        raw = (response.text or "").strip()
        parsed = self._parse_json(raw)
        sections = [
            DraftSection(heading=s.get("heading", "섹션"), body=s.get("body", ""))
            for s in parsed.get("sections", [])
        ]
        for i, section in enumerate(sections):
            if i < len(images):
                section.image_asset_ids = [images[i].id]

        default_category = job.product_category or "맛집/카페"
        return PostDraft(
            job_id=job.id,
            title=parsed.get("title") or f"{job.product_name} 방문 후기",
            meta_description=parsed.get("meta_description", ""),
            sections=sections,
            full_markdown=parsed.get("full_markdown", ""),
            focus_keyword=parsed.get("focus_keyword") or job.keyword or job.product_name,
            tags=parsed.get("tags") or [],
            category=parsed.get("category") or default_category,
            image_observations=parsed.get("image_observations", ""),
            raw_llm_output=raw,
        )

    def _build_user_prompt(
        self,
        job: ContentJob,
        research: KeywordResearch | None,
        images: list[ImageAsset],
    ) -> str:
        related = ""
        suggested = ""
        competitors = ""
        if research:
            related = ", ".join(research.related_keywords)
            suggested = research.suggested_title or ""
            if research.competitor_posts:
                lines = []
                for idx, post in enumerate(research.competitor_posts[:5], start=1):
                    preview = post.content_preview or post.snippet
                    if preview:
                        preview = preview[:200].replace("\n", " ")
                    lines.append(f"{idx}. {post.title} — {preview}")
                competitors = "\n".join(lines)

        return f"""다음 장소의 네이버 블로그 플레이스 리뷰를 작성해 주세요.

장소명: {job.product_name}
유형: {job.product_category or "(미지정 — 카페/맛집/공원 등)"}
타깃 키워드: {job.keyword or job.product_name}
네이버 지도·공식 URL: {job.target_url or "(없음)"}
방문 메모 (작성자 직접 입력): {job.extra_notes or "(없음)"}
추천 제목 힌트: {suggested or "(없음)"}
연관 키워드: {related or "(없음)"}
경쟁 블로그 참고 (표현·구조만 참고, 문장 복사 금지):
{competitors or "(없음)"}
첨부 사진: {len(images)}장

사진은 제가 직접 방문해 촬영한 것입니다. 사진과 방문 메모를 중심으로 솔직한 후기를 작성하세요.
경쟁 글은 SEO·제목 스타일 참고용이며 내용을 베끼지 마세요.
영업시간·가격·주소는 메모에 없으면 추측하지 마세요.
"""

    def _parse_json(self, raw: str) -> dict:
        text = raw.strip()
        fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
        if fence:
            text = fence.group(1).strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            logger.exception("Gemini JSON 파싱 실패")
            return {
                "title": "원고 생성 결과 (파싱 실패 — 원문 확인)",
                "meta_description": "",
                "focus_keyword": "",
                "tags": [],
                "category": "맛집/카페",
                "image_observations": "",
                "sections": [{"heading": "원문", "body": raw}],
                "full_markdown": raw,
            }


gemini_writer = GeminiWriterService()
