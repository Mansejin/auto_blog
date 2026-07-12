"""토픽/키워드 엔진 — 네이버 블로그 리서치 + 주제 추천."""
from __future__ import annotations

import asyncio
import logging
import re

from src.config import settings
from src.shared.schemas import KeywordResearch, NaverBlogSnippet
from src.topic_engine.naver_blog_crawl import read_blog_post, search_blogs

logger = logging.getLogger(__name__)


class TopicEngineService:
    """플레이스 키워드 조사 및 경쟁 블로그 리서치."""

    async def research_keyword(self, keyword: str, place_name: str) -> KeywordResearch:
        base = (keyword or place_name).strip()
        if not base:
            base = place_name

        competitor_posts: list[NaverBlogSnippet] = []
        related_keywords: list[str] = []
        suggested_title: str | None = None
        competition: str | None = None
        crawl_error: str | None = None

        if settings.naver_blog_crawl_enabled:
            try:
                competitor_posts, related_keywords, suggested_title, competition = (
                    await self._crawl_naver_blogs(base, place_name)
                )
            except Exception as exc:
                # ToS 위험: 크롤 실패 시에도 원고 생성은 계속 진행
                logger.warning("네이버 블로그 리서치 실패 keyword=%s: %s", base, exc)
                crawl_error = str(exc)

        if not related_keywords:
            related_keywords = self._fallback_related_keywords(base, place_name)
        if not suggested_title:
            suggested_title = f"{place_name} 방문 후기 — {base} 솔직 리뷰"
        if not competition:
            competition = "medium"

        meta: dict = {"source": "naver_blog_crawl" if competitor_posts else "fallback"}
        if crawl_error:
            meta["crawl_error"] = crawl_error

        return KeywordResearch(
            keyword=base,
            search_volume_estimate=len(competitor_posts) * 1_500 if competitor_posts else None,
            competition=competition,
            related_keywords=related_keywords,
            suggested_title=suggested_title,
            competitor_posts=competitor_posts,
            meta=meta,
        )

    async def search_blogs(self, keyword: str, *, count: int | None = None) -> list[NaverBlogSnippet]:
        """API용 — 검색만 수행 (본문 미리보기 없음)."""
        query = keyword.strip()
        if not query:
            return []

        result = await search_blogs(
            query,
            count=count or settings.naver_blog_crawl_max_results,
            timeout=settings.naver_blog_crawl_timeout,
            request_delay=settings.naver_blog_crawl_request_delay,
        )
        return [
            NaverBlogSnippet(
                url=item["url"],
                mobile_url=item.get("mobile_url", ""),
                author=item.get("author", ""),
                title=item.get("title", ""),
                snippet=item.get("snippet", ""),
            )
            for item in result.get("results", [])
        ]

    async def _crawl_naver_blogs(
        self,
        keyword: str,
        place_name: str,
    ) -> tuple[list[NaverBlogSnippet], list[str], str | None, str | None]:
        # ToS 위험: 네이버 검색 HTML 직접 파싱 — 요청 간격 유지
        search_result = await search_blogs(
            keyword,
            count=settings.naver_blog_crawl_max_results,
            timeout=settings.naver_blog_crawl_timeout,
            request_delay=settings.naver_blog_crawl_request_delay,
        )
        raw_results = search_result.get("results", [])
        snippets: list[NaverBlogSnippet] = []

        read_limit = max(0, settings.naver_blog_crawl_read_top_n)
        preview_len = settings.naver_blog_crawl_content_preview_len

        for idx, item in enumerate(raw_results):
            content_preview = ""
            if idx < read_limit:
                if idx > 0 and settings.naver_blog_crawl_request_delay > 0:
                    await asyncio.sleep(settings.naver_blog_crawl_request_delay)
                try:
                    post = await read_blog_post(
                        item.get("mobile_url") or item.get("url", ""),
                        max_length=preview_len,
                        timeout=settings.naver_blog_crawl_timeout,
                    )
                    content_preview = str(post.get("content", ""))
                    if not item.get("title") and post.get("title"):
                        item["title"] = str(post["title"])
                except Exception as exc:
                    logger.debug("블로그 본문 읽기 실패 url=%s: %s", item.get("url"), exc)

            snippets.append(
                NaverBlogSnippet(
                    url=item.get("url", ""),
                    mobile_url=item.get("mobile_url", ""),
                    author=item.get("author", ""),
                    title=item.get("title", ""),
                    snippet=item.get("snippet", ""),
                    content_preview=content_preview,
                )
            )

        related = self._derive_related_keywords(keyword, place_name, snippets)
        suggested = self._derive_suggested_title(place_name, keyword, snippets)
        competition = self._estimate_competition(len(snippets))
        return snippets, related, suggested, competition

    def _derive_related_keywords(
        self,
        keyword: str,
        place_name: str,
        posts: list[NaverBlogSnippet],
    ) -> list[str]:
        tokens: list[str] = []
        for post in posts:
            for text in (post.title, post.snippet, post.content_preview):
                tokens.extend(self._tokenize_korean(text))

        freq: dict[str, int] = {}
        for token in tokens:
            if len(token) < 2:
                continue
            if token in {keyword, place_name}:
                continue
            freq[token] = freq.get(token, 0) + 1

        ranked = sorted(freq.items(), key=lambda x: (-x[1], x[0]))
        related = [word for word, _ in ranked[:8]]

        defaults = [
            f"{keyword} 후기",
            f"{keyword} 메뉴",
            f"{keyword} 분위기",
            f"{place_name} 주차",
            f"{place_name} 데이트",
        ]
        for item in defaults:
            if item not in related:
                related.append(item)
            if len(related) >= 10:
                break
        return related[:10]

    def _derive_suggested_title(
        self,
        place_name: str,
        keyword: str,
        posts: list[NaverBlogSnippet],
    ) -> str | None:
        for post in posts:
            title = post.title.strip()
            if not title:
                continue
            if place_name in title or keyword in title:
                return self._normalize_title(title, place_name)
        if posts and posts[0].title:
            return self._normalize_title(posts[0].title, place_name)
        return None

    def _normalize_title(self, title: str, place_name: str) -> str:
        cleaned = re.sub(r"\s+", " ", title).strip()
        if place_name and place_name not in cleaned:
            return f"{place_name} {cleaned}"
        return cleaned[:80]

    def _estimate_competition(self, result_count: int) -> str:
        if result_count >= 7:
            return "high"
        if result_count >= 4:
            return "medium"
        return "low"

    def _tokenize_korean(self, text: str) -> list[str]:
        if not text:
            return []
        parts = re.split(r"[^\w가-힣]+", text)
        stop = {"후기", "리뷰", "네이버", "블로그", "방문", "추천", "맛집", "카페", "서울"}
        return [p for p in parts if p and p not in stop]

    def _fallback_related_keywords(self, keyword: str, place_name: str) -> list[str]:
        base = keyword or place_name
        return [
            f"{base} 후기",
            f"{base} 메뉴",
            f"{base} 분위기",
            f"{base} 주차",
            f"{place_name} 가볼만한곳",
            f"{place_name} 데이트",
        ]

    async def suggest_topics(self, category: str, count: int = 5) -> list[dict[str, str]]:
        templates = [
            {"keyword": f"{category} 추천", "product_name": f"인기 {category} 모음"},
            {"keyword": f"{category} 데이트", "product_name": f"분위기 좋은 {category}"},
            {"keyword": f"{category} 맛집", "product_name": f"{category} 현지인 추천"},
            {"keyword": f"가성비 {category}", "product_name": f"가성비 {category} 리스트"},
            {"keyword": f"{category} 주차", "product_name": f"주차 편한 {category}"},
        ]
        return templates[:count]
