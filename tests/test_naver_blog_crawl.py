"""naver_blog_crawl 파서 단위 테스트 (네트워크 불필요)."""
from __future__ import annotations

from src.topic_engine.naver_blog_crawl import _parse_search_results, parse_blog_content


def test_parse_search_results_extracts_blog_entries() -> None:
    html = """
    <a href="https://blog.naver.com/testuser/1234567890">
      <span class="headline1">강남 카페 추천 맛집</span>
    </a>
    <a href="https://blog.naver.com/testuser/1234567890">
      <span class="body1">분위기 좋은 카페 후기입니다.</span>
    </a>
    """
    results = _parse_search_results(html)
    assert len(results) == 1
    assert results[0]["author"] == "testuser"
    assert "강남 카페" in results[0]["title"]
    assert "후기" in results[0]["snippet"]


def test_parse_blog_content_extracts_title_and_body() -> None:
    html = """
    <html><head><title>홍대 맛집 후기 : 네이버 블로그</title></head>
    <body>
      <div class="se-main-container">
        <p>첫 방문 인상이 좋았습니다.</p>
        <p>메뉴는 직접 확인하세요.</p>
      </div>
    </body></html>
    """
    title, content = parse_blog_content(html)
    assert "홍대 맛집" in title
    assert "첫 방문" in content
