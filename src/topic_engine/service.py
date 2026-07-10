"""토픽/키워드 엔진 — 플레이스 리뷰용 스텁."""
from __future__ import annotations

import asyncio
import random

from src.shared.schemas import KeywordResearch


class TopicEngineService:
    """플레이스 키워드 조사 및 주제 추천 (현재: 목 데이터)."""

    async def research_keyword(self, keyword: str, place_name: str) -> KeywordResearch:
        await asyncio.sleep(0.1)

        base = keyword or place_name
        mock_related = [
            f"{base} 후기",
            f"{base} 메뉴",
            f"{base} 분위기",
            f"{base} 주차",
            f"{place_name} 가볼만한곳",
            f"{place_name} 데이트",
        ]

        return KeywordResearch(
            keyword=base,
            search_volume_estimate=random.randint(2_000, 80_000),
            competition=random.choice(["low", "medium", "high"]),
            related_keywords=mock_related,
            naver_datalab_trend=[random.uniform(20, 100) for _ in range(8)],
            suggested_title=f"{place_name} 방문 후기 — {base} 솔직 리뷰",
        )

    async def suggest_topics(self, category: str, count: int = 5) -> list[dict[str, str]]:
        templates = [
            {"keyword": f"{category} 추천", "product_name": f"인기 {category} 모음"},
            {"keyword": f"{category} 데이트", "product_name": f"분위기 좋은 {category}"},
            {"keyword": f"{category} 맛집", "product_name": f"{category} 현지인 추천"},
            {"keyword": f"가성비 {category}", "product_name": f"가성비 {category} 리스트"},
            {"keyword": f"{category} 주차", "product_name": f"주차 편한 {category}"},
        ]
        return templates[:count]
