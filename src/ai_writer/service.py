"""Google Gemini 기반 IT 리뷰 원고 작성기.

제품 사진을 멀티모달 입력으로 넘겨, 시각적 관찰 + 사용자 메타로
네이버 블로그용 IT 리뷰 원고를 생성합니다.
"""
from __future__ import annotations

import json
import logging
import mimetypes
import re
from pathlib import Path

from src.config import settings
from src.shared.schemas import (
    ContentJob,
    DraftSection,
    ImageAsset,
    KeywordResearch,
    PostDraft,
)

logger = logging.getLogger(__name__)

IT_REVIEW_SYSTEM_PROMPT = """당신은 한국어 IT/전자기기 실사용 리뷰 전문 블로거입니다.
네이버 블로그에 올릴 IT 제품 리뷰 원고를 작성합니다.

규칙:
1. 업로드된 제품 사진을 꼼꼼히 보고, 사진에서 실제로 보이는 디자인·구성품·디테일만 서술하세요.
2. 사진에 없는 스펙을 단정하지 마세요. 모를 때는 "공식 스펙 확인 필요"로 표시하세요.
3. 톤: 친근하지만 정보 밀도 높은 실사용 리뷰. 과장 광고 문구 금지.
4. 구성은 반드시 아래 섹션 순서를 따르세요:
   - 개요/첫인상
   - 구성품 & 디자인
   - 주요 기능·스펙 (사진·제공 정보 기준)
   - 실사용 장점
   - 아쉬운 점
   - 이런 분께 추천
   - 총평
5. 각 섹션 body는 네이버 블로그에 바로 붙여넣기 좋은 문단(3~8문장)으로 작성하세요.
6. 반드시 아래 JSON만 출력하세요. 마크다운 코드펜스 금지.

{
  "title": "네이버 검색에 강한 제목",
  "meta_description": "120자 이내 요약",
  "focus_keyword": "핵심 키워드",
  "tags": ["태그1", "태그2"],
  "category": "IT/디지털",
  "image_observations": "사진에서 관찰한 내용 요약",
  "sections": [
    {"heading": "섹션제목", "body": "본문", "image_hints": ["첫 번째 사진", "제품 정면"]}
  ],
  "full_markdown": "전체 글을 마크다운으로 이어붙인 버전"
}
"""


class GeminiWriterService:
    """Gemini 멀티모달로 원고를 생성합니다."""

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

    async def write_review(
        self,
        job: ContentJob,
        images: list[ImageAsset],
        research: KeywordResearch | None = None,
    ) -> PostDraft:
        """제품 이미지 + 메타로 IT 리뷰 초안 생성."""
        if not images:
            raise ValueError("원고 생성에는 최소 1장의 제품 사진이 필요합니다.")

        client = self._get_client()
        from google.genai import types

        parts: list = []

        # 사용자 컨텍스트
        parts.append(types.Part.from_text(text=self._build_user_prompt(job, research, images)))

        # 제품 사진들 (Gemini vision)
        for idx, asset in enumerate(images, start=1):
            path = Path(asset.stored_path)
            if not path.exists():
                logger.warning("이미지 파일 없음: %s", path)
                continue
            mime = mimetypes.guess_type(path.name)[0] or "image/jpeg"
            data = path.read_bytes()
            parts.append(types.Part.from_text(text=f"[사진 {idx}] 파일명: {asset.original_filename}"))
            parts.append(types.Part.from_bytes(data=data, mime_type=mime))

        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=parts,
            config=types.GenerateContentConfig(
                system_instruction=IT_REVIEW_SYSTEM_PROMPT,
                temperature=settings.gemini_temperature,
                max_output_tokens=settings.gemini_max_output_tokens,
                response_mime_type="application/json",
            ),
        )

        raw = (response.text or "").strip()
        parsed = self._parse_json(raw)
        sections = [
            DraftSection(
                heading=s.get("heading", "섹션"),
                body=s.get("body", ""),
                image_asset_ids=[],  # 오케스트레이터가 매핑 가능
            )
            for s in parsed.get("sections", [])
        ]

        # 섹션에 이미지를 순서대로 힌트 매핑 (간단 MVP)
        for i, section in enumerate(sections):
            if i < len(images):
                section.image_asset_ids = [images[i].id]

        return PostDraft(
            job_id=job.id,
            title=parsed.get("title") or f"{job.product_name} 실사용 리뷰",
            meta_description=parsed.get("meta_description", ""),
            sections=sections,
            full_markdown=parsed.get("full_markdown", ""),
            focus_keyword=parsed.get("focus_keyword") or job.keyword or job.product_name,
            tags=parsed.get("tags") or [],
            category=parsed.get("category") or job.product_category or "IT/디지털",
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
        if research:
            related = ", ".join(research.related_keywords)
            suggested = research.suggested_title or ""

        return f"""다음 제품의 실사용 IT 리뷰를 작성해 주세요.

제품명: {job.product_name}
카테고리: {job.product_category or "(미지정)"}
타깃 키워드: {job.keyword or job.product_name}
제품 URL: {job.target_url or "(없음)"}
작성자 추가 메모: {job.extra_notes or "(없음)"}
추천 제목 힌트: {suggested or "(없음)"}
연관 키워드: {related or "(없음)"}
첨부 사진 수: {len(images)}장

사진은 제가 직접 촬영한 제품 사진입니다. 사진에 보이는 내용을 중심으로 리뷰를 작성하세요.
"""

    def _parse_json(self, raw: str) -> dict:
        text = raw.strip()
        # 혹시 코드펜스가 섞여 온 경우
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
                "category": "IT/디지털",
                "image_observations": "",
                "sections": [{"heading": "원문", "body": raw}],
                "full_markdown": raw,
            }


gemini_writer = GeminiWriterService()
