# 워크스트림 02 — AI Writer (초안 생성)

**담당 경로**: `src/ai_writer/`  
**계약 스키마**: `ContentJob` (입력), `PostDraft` (출력)  
**독립 실행**: OPENAI_API_KEY 없어도 stub 모드로 실행 가능

---

## 목표
IT 제품 리뷰에 최적화된 블로그 초안을 LLM으로 자동 생성한다.  
네이버 SEO에 맞는 구조(제목, 섹션, 태그, 메타 설명)를 갖춘 초안을 반환한다.

## 현재 상태 (스텁)
- `OPENAI_API_KEY` 없을 때: `_mock_draft()` 반환 (TODO 플레이스홀더)
- `OPENAI_API_KEY` 있을 때: OpenAI API 호출하나 파싱 로직 미완성

## 구현해야 할 것

### Phase 1 (MVP)
- [ ] LLM 응답 파싱 로직 완성 (`_parse_llm_output`)
  - 섹션 헤딩 추출 (## 마크다운 파싱)
  - 메타 디스크립션, 태그 추출
- [ ] 프롬프트 템플릿 완성
  - IT_REVIEW_SYSTEM_PROMPT 정교화
  - 카테고리별 변형 (스마트폰 vs 노트북 vs 이어폰)
- [ ] Few-shot 예시 삽입 (3개 이상 고품질 리뷰 예시)

### Phase 2 (v1.0)
- [ ] 섹션별 분할 생성 (토큰 한도 초과 시)
- [ ] SEO 점수 자동 계산 (키워드 밀도, 헤딩 구조)
- [ ] 초안 재생성 / 특정 섹션만 재작성 API

### Phase 3 (v2.0)
- [ ] 로컬 LLM 지원 (Ollama 엔드포인트)
- [ ] 이전 인기 포스팅 스타일 학습 (fine-tuning 또는 RAG)

## 프롬프트 설계 가이드
```
시스템 프롬프트:
- 전문 IT 리뷰어 페르소나
- 네이버 블로그 SEO 규칙
- 출력 형식 (JSON 또는 마크다운 섹션)

유저 프롬프트:
- 제품명, 키워드, 카테고리
- 특별 강조 사항 (선택)
```

## 수락 기준 (MVP)
- `POST /api/drafts/generate` 호출 시 `PostDraft` 반환
- `sections` 배열에 최소 4개 섹션 포함
- OPENAI_API_KEY 없어도 stub 초안 반환 (200 응답)

## 테스트 방법
```bash
curl -X POST http://localhost:8000/api/drafts/generate \
  -H "Content-Type: application/json" \
  -d '{"keyword":"아이폰16리뷰","product_name":"아이폰16Pro","product_category":"스마트폰"}'
```

## 범위 외
- 키워드 조사 — Topic Engine 담당
- 이미지 처리 — Image Pipeline 담당
- 게시 — Naver Publisher 담당
