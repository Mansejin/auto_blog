# 워크스트림 04 — Naver Publisher (게시)

**담당 경로**: `src/naver_publisher/`  
**계약 스키마**: `PostDraft` (입력), `PublishResult` (출력)  
**독립 실행**: Draft 스키마만 있으면 가능

---

## ⚠️ 중요: 법적/정책 고지

네이버는 공식 블로그 포스팅 API를 외부에 공개하지 않습니다.  
브라우저 자동화를 통한 게시는 **네이버 이용약관 제17조** 위반 가능성이 있습니다.

**권장 접근법 (단계별)**:
1. **수동 내보내기** (현재 구현): HTML 파일 생성 → 사용자가 직접 복붙
2. **반자동화**: 네이버 에디터 열기 + 내용 클립보드 복사 (Playwright, 단 위험)
3. **완전 자동화**: 주의 요망 — 계정 정지 위험

---

## 현재 상태 (스텁)
- `publish()`: 스텁 성공 응답 (실제 게시 없음)
- `export_html()`: **구현됨** — 수동 복붙용 HTML 생성

## 구현해야 할 것

### Phase 1 (MVP) — 수동 내보내기
- [ ] HTML 내보내기 품질 개선
  - 네이버 에디터 호환 HTML 구조
  - 이미지 태그를 `<img src="{공개URL}">` 형식으로
  - 스타일 인라인화
- [ ] 내보내기 UI (`/jobs/{job_id}/export` 버튼)

### Phase 2 (v1.0) — 반자동화 (ToS 위험 인지 필요)
- [ ] Playwright 설치 및 기본 로그인 세션 관리
  ```python
  from playwright.async_api import async_playwright
  async with async_playwright() as p:
      browser = await p.chromium.launch()
      # 로그인 → 쿠키 저장
  ```
- [ ] 쿠키 파일 암호화 저장 (`data/session/`)
- [ ] 에디터 열기 + 제목/본문 자동 입력
- [ ] CAPTCHA 감지 → 자동 중단, 사용자 알림

### Phase 3 (v2.0) — 완전 자동화
- [ ] 이미지 업로드 자동화 (에디터 파일 첨부)
- [ ] 태그, 카테고리 자동 설정
- [ ] 예약 게시 (네이버 에디터 예약 기능 활용)
- [ ] 게시 후 URL 수집 및 저장

## PublishResult 스키마
```python
PublishResult(
    job_id=...,
    draft_id=...,
    platform="naver",
    post_url="https://blog.naver.com/{blog_id}/{post_id}",
    success=True,
)
```

## 수락 기준 (MVP)
- `GET /api/publish/{draft_id}/export` → HTML 파일 응답 (200)
- HTML에 제목, 섹션, 태그 포함
- 네이버 에디터에 붙여넣기 가능한 형식

## 테스트 방법
```bash
# HTML 내보내기 (draft_id 필요 — 먼저 /api/drafts/generate 호출)
curl http://localhost:8000/api/publish/{draft_id}/export > review.html
# 브라우저에서 review.html 열어 내용 확인
```

## 범위 외
- 초안 생성 — AI Writer 담당
- 이미지 처리 — Image Pipeline 담당
