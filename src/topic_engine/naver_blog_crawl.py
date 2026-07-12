"""네이버 블로그 검색·원문 읽기 — MIT 오픈소스 기반 적응.

원본: nomadamas/k-skill — naver-blog-research
  https://github.com/nomadamas/k-skill/tree/main/naver-blog-research
  License: MIT

ToS 위험: 네이버 검색·블로그 HTML을 직접 요청합니다. 대량·상업적 크롤링은
이용약관 위반 및 IP 차단 위험이 있으므로 소량 리서치 용도로만 사용하세요.
"""
from __future__ import annotations

import asyncio
import re
import urllib.parse
from html import unescape

import httpx

TAG_RE = re.compile(r"<[^>]+>")

SEARCH_URL = "https://search.naver.com/search.naver"
DEFAULT_COUNT = 10
MAX_COUNT = 30
FIRST_PAGE_START = 1
RESULTS_PER_PAGE = 15

DESKTOP_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "ko,en-US;q=0.9,en;q=0.8",
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36"
    ),
}

MOBILE_UA = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
)

MOBILE_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "ko,en-US;q=0.9,en;q=0.8",
    "User-Agent": MOBILE_UA,
}

BLOG_ANCHOR_PATTERN = re.compile(
    r'<a[^>]*href="(https?://blog\.naver\.com/([a-zA-Z0-9_]+)/(\d+))"[^>]*>(.*?)</a>',
    re.DOTALL,
)

BR_RE = re.compile(r"<br\s*/?>", re.IGNORECASE)
BLOCK_END_RE = re.compile(r"</(p|div|li)>", re.IGNORECASE)
WHITESPACE_RE = re.compile(r"[ \t]+")
BLANK_LINES_RE = re.compile(r"\n{3,}")
TITLE_PATTERN = re.compile(r"<title[^>]*>(.*?)</title>", re.DOTALL | re.IGNORECASE)
SCRIPT_STYLE_RE = re.compile(r"<(script|style|noscript)[^>]*>.*?</\1>", re.DOTALL | re.IGNORECASE)
PC_BLOG_RE = re.compile(r"^https?://blog\.naver\.com/")
BLOG_ID_RE = re.compile(r"blog\.naver\.com/([a-zA-Z0-9_]+)/(\d+)")

_NAVER_DOMAINS = (".naver.com", ".naver.net", ".pstatic.net")


def _strip_html(text: str) -> str:
    return unescape(TAG_RE.sub("", text)).strip()


def _build_search_params(query: str, start: int = FIRST_PAGE_START, sort: str = "sim") -> dict[str, str]:
    return {
        "query": query,
        "ssc": "tab.blog.all",
        "sm": "tab_jum" if start <= FIRST_PAGE_START else "tab_pge",
        "start": str(start),
        "nso": {"sim": "so:r,p:all,a:all", "date": "so:dd,p:all,a:all"}.get(sort, "so:r,p:all,a:all"),
    }


def _parse_search_results(html: str) -> list[dict[str, str]]:
    results: list[dict[str, str]] = []
    pending: dict[str, dict[str, str]] = {}

    for full_url, user_id, post_id, inner_html in BLOG_ANCHOR_PATTERN.findall(html):
        if full_url not in pending:
            pending[full_url] = {
                "url": full_url,
                "mobile_url": f"https://m.blog.naver.com/{user_id}/{post_id}",
                "author": user_id,
                "title": "",
                "snippet": "",
            }

        text = _strip_html(inner_html)
        if not text:
            continue

        entry = pending[full_url]
        if "headline1" in inner_html or "text-type-headline" in inner_html:
            if not entry["title"]:
                entry["title"] = text
        elif "body1" in inner_html or "text-type-body" in inner_html:
            if not entry["snippet"]:
                entry["snippet"] = text
        elif not entry["title"]:
            entry["title"] = text

    for entry in pending.values():
        results.append(entry)

    return results


def _to_mobile_url(url: str) -> str:
    url = url.strip()
    url = PC_BLOG_RE.sub("https://m.blog.naver.com/", url)
    if not url.startswith("https://m.blog.naver.com/"):
        match = BLOG_ID_RE.search(url)
        if match:
            url = f"https://m.blog.naver.com/{match.group(1)}/{match.group(2)}"
    return url


def _is_naver_url(url: str) -> bool:
    host = urllib.parse.urlparse(url).hostname or ""
    return any(host == domain.lstrip(".") or host.endswith(domain) for domain in _NAVER_DOMAINS)


def _extract_div_block(html: str, start_pos: int) -> str:
    tag_start = html.rfind("<div", 0, start_pos)
    if tag_start < 0:
        tag_start = start_pos

    depth = 0
    pos = tag_start
    started = False
    length = len(html)
    while pos < length:
        if html[pos : pos + 4] == "<!--":
            end = html.find("-->", pos + 4)
            pos = end + 3 if end >= 0 else length
            continue
        if html[pos : pos + 4] == "<div" and (pos + 4 >= length or html[pos + 4] in (" ", ">", "\t", "\n", "/")):
            depth += 1
            started = True
        elif html[pos : pos + 6] == "</div>":
            depth -= 1
            if started and depth == 0:
                return html[tag_start : pos + 6]
        pos += 1

    return html[tag_start:]


def _extract_title(html: str) -> str:
    match = TITLE_PATTERN.search(html)
    if not match:
        return ""
    title = unescape(TAG_RE.sub("", match.group(1))).strip()
    return re.sub(r"\s*[-:|]?\s*네이버\s*블로그$", "", title).strip()


def _extract_content_area(html: str) -> str:
    cleaned = SCRIPT_STYLE_RE.sub("", html)

    match = re.search(r'class="[^"]*\bse-main-container\b[^"]*"', cleaned)
    if match:
        return _extract_div_block(cleaned, match.start())

    for class_name in ("post_ct", "postViewArea", "post-view"):
        match = re.search(rf'class="[^"]*\b{re.escape(class_name)}\b[^"]*"', cleaned)
        if match:
            return _extract_div_block(cleaned, match.start())

    marker = cleaned.find('id="viewTypeSelector"')
    if marker >= 0:
        return _extract_div_block(cleaned, marker)

    return ""


def _extract_text(html_fragment: str) -> str:
    text = BR_RE.sub("\n", html_fragment)
    text = BLOCK_END_RE.sub("\n", text)
    text = TAG_RE.sub("", text)
    text = unescape(text)

    lines = []
    for line in text.split("\n"):
        stripped = WHITESPACE_RE.sub(" ", line).strip()
        if stripped:
            lines.append(stripped)

    result = "\n".join(lines)
    result = BLANK_LINES_RE.sub("\n\n", result)
    return result.strip()


def parse_blog_content(html: str, *, max_length: int = 0) -> tuple[str, str]:
    """HTML에서 (제목, 본문) 추출."""
    title = _extract_title(html)
    content = _extract_text(_extract_content_area(html))
    if max_length > 0 and len(content) > max_length:
        content = content[:max_length] + "..."
    return title, content


async def fetch_search_page(
    client: httpx.AsyncClient,
    query: str,
    *,
    start: int = 1,
    sort: str = "sim",
) -> str:
    params = _build_search_params(query, start=start, sort=sort)
    url = f"{SEARCH_URL}?{urllib.parse.urlencode(params)}"
    response = await client.get(url, headers=DESKTOP_HEADERS)
    if response.status_code >= 400:
        raise RuntimeError(
            f"네이버 검색 HTTP {response.status_code}. "
            "요청이 차단되었을 수 있습니다. 잠시 후 다시 시도하세요."
        )
    return response.text


async def search_blogs(
    query: str,
    *,
    count: int = DEFAULT_COUNT,
    sort: str = "sim",
    timeout: float = 15.0,
    request_delay: float = 0.5,
) -> dict[str, object]:
    """네이버 블로그 검색 — 구조화된 결과 반환."""
    count = max(1, min(count, MAX_COUNT))
    all_results: list[dict[str, str]] = []
    seen_urls: set[str] = set()
    start = FIRST_PAGE_START
    max_pages = (count // RESULTS_PER_PAGE) + 3

    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        for page_num in range(max_pages):
            if len(all_results) >= count:
                break

            if page_num > 0 and request_delay > 0:
                await asyncio.sleep(request_delay)

            html = await fetch_search_page(client, query, start=start, sort=sort)
            page_results = _parse_search_results(html)[:RESULTS_PER_PAGE]

            if not page_results:
                break

            new_count = 0
            for result in page_results:
                if result["url"] not in seen_urls:
                    seen_urls.add(result["url"])
                    all_results.append(result)
                    new_count += 1
                    if len(all_results) >= count:
                        break

            if new_count == 0:
                break

            start += RESULTS_PER_PAGE

    return {
        "query": query,
        "total_results": len(all_results),
        "results": all_results,
    }


async def read_blog_post(
    url: str,
    *,
    max_length: int = 800,
    timeout: float = 20.0,
) -> dict[str, object]:
    """모바일 블로그 URL에서 본문 추출."""
    mobile_url = _to_mobile_url(url)
    if not _is_naver_url(mobile_url):
        raise ValueError(f"네이버 블로그 URL이 아닙니다: {url}")

    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        response = await client.get(mobile_url, headers=MOBILE_HEADERS)
        if response.status_code >= 400:
            raise RuntimeError(
                f"네이버 블로그 HTTP {response.status_code} ({mobile_url}). "
                "게시물이 없거나 접근이 제한되었을 수 있습니다."
            )
        html = response.text

    title, content = parse_blog_content(html, max_length=max_length)
    result: dict[str, object] = {
        "url": mobile_url,
        "title": title,
        "content": content,
        "char_count": len(content),
    }
    if not content:
        result["warning"] = "본문 영역을 찾지 못했습니다. 네이버 HTML 구조가 변경되었을 수 있습니다."
    return result
