# 워크스트림 01 — Topic Engine (키워드 / 주제 발굴)

**담당 경로**: `src/topic_engine/`  
**계약 스키마**: `src/shared/schemas.py` → `KeywordResearch`  
**독립 실행**: 가능 (다른 모듈 불필요)

---

## 목표
네이버 IT 리뷰 블로그에 적합한 키워드를 자동으로 발굴하고, SEO 기반 포스팅 주제를 추천한다.

## 현재 상태 (스텁)
- `research_keyword()`: 목(mock) 데이터 반환
- `suggest_topics()`: 하드코딩된 템플릿 반환

## 구현해야 할 것

### Phase 1 (MVP)
- [ ] 네이버 자동완성 API로 연관 키워드 수집
  ```
  GET https://ac.search.naver.com/nx/ac?q={keyword}&con=1&frm=nv&ans=2&target=nx
  ```
- [ ] 검색 결과 페이지 블로그 수 파악 (경쟁 분석 프록시)
- [ ] `KeywordResearch` 스키마에 맞춰 실제 데이터 반환

### Phase 2 (v1.0)
- [ ] 네이버 DataLab 검색어 트렌드 API 연동
  - API 키 필요: https://developers.naver.com/docs/serviceapi/datalab/search/
  - `naver_datalab_trend` 필드 채우기
- [ ] 카테고리별 상위 블로그 분석 (포스트 수, 업데이트 빈도)

### Phase 3 (v2.0)
- [ ] 경쟁 블로그 순위 추적
- [ ] 키워드 클러스터링 (유사 키워드 그룹화)
- [ ] 트렌드 기반 자동 주제 추천 스케줄링

## 수락 기준 (MVP)
- `GET /api/topics/research?keyword=아이폰16&product_name=아이폰16Pro` 호출 시 200 응답
- `related_keywords` 배열에 최소 3개 키워드 포함
- 응답 시간 5초 이내

## 테스트 방법
```bash
# 서버 실행 후
curl "http://localhost:8000/api/topics/research?keyword=아이폰16리뷰&product_name=아이폰16Pro"
curl "http://localhost:8000/api/topics/suggest?category=스마트폰&count=5"
```

## 범위 외 (Out of Scope)
- AI 작성, 이미지 처리, 게시 로직 — 다른 워크스트림 담당
- DB 영속화 — Orchestrator 워크스트림 담당
