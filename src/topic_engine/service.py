"""토픽/키워드 엔진 서비스 — 스텁 구현.

TODO (실제 구현 시):
- 네이버 DataLab API 연동으로 검색량 트렌드 수집
- 네이버 쇼핑/블로그 검색 결과 스크래핑으로 경쟁 분석
- 제품 카테고리별 SEO 키워드 클러스터링
- 연관 키워드 확장 (자동완성 크롤링)
"""
from __future__ import annotations

import asyncio
import random

from src.shared.schemas import KeywordResearch


class TopicEngineService:
    """키워드 조사 및 주제 추천."""

    async def research_keyword(self, keyword: str, product_name: str) -> KeywordResearch:
        """키워드 조사 실행 (현재: 목 데이터 반환)."""
        # TODO: 실제 DataLab API + 크롤링으로 교체
        await asyncio.sleep(0.1)  # I/O 시뮬레이션

        mock_related = [
            f"{keyword} 추천",
            f"{keyword} 비교",
            f"{keyword} 가격",
            f"{product_name} 리뷰",
            f"{product_name} 단점",
        ]

        return KeywordResearch(
            keyword=keyword,
            search_volume_estimate=random.randint(1_000, 50_000),
            competition=random.choice(["low", "medium", "high"]),
            related_keywords=mock_related,
            naver_datalab_trend=[random.uniform(20, 100) for _ in range(8)],
            suggested_title=f"[실사용 리뷰] {product_name} — {keyword} 완벽 분석",
        )

    async def suggest_topics(
        self, category: str, count: int = 5
    ) -> list[dict[str, str]]:
        """카테고리 기반 주제 추천 (현재: 하드코딩 목 데이터)."""
        # TODO: 트렌드 크롤링 기반으로 교체
        templates = [
            {"keyword": f"{category} 추천", "product_name": f"인기 {category} TOP 5"},
            {"keyword": f"{category} 비교", "product_name": f"{category} 브랜드 비교"},
            {"keyword": f"가성비 {category}", "product_name": f"가성비 {category} 선택 가이드"},
            {"keyword": f"{category} 단점", "product_name": f"{category} 솔직 리뷰"},
            {"keyword": f"{category} 구매 가이드", "product_name": f"{category} 구매 전 체크리스트"},
        ]
        return templates[:count]
