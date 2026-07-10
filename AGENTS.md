# AGENTS.md — Cursor 에이전트 가이드라인

이 파일은 Cursor 에이전트가 이 저장소에서 작업할 때 따라야 할 규칙을 정의합니다.

## 프로젝트 개요

**목적**: 네이버 IT 리뷰 블로그 자동화 (Python FastAPI 웹앱)  
**스택**: Python 3.11, FastAPI, SQLModel, Pydantic v2, Playwright, OpenAI-compatible LLM

## 핵심 규칙

### 계약 파일 (최우선 보호)
```
src/shared/schemas.py
```
- 이 파일은 모든 모듈의 인터페이스 계약입니다.
- **수정 시 반드시 영향받는 모든 모듈을 함께 업데이트하세요.**
- 새 필드 추가는 `Optional` 또는 기본값 있는 형태로만 (하위 호환성 유지).

### 모듈 경계
```
src/topic_engine/   ← 독립 모듈, 다른 src/ 모듈 import 금지
src/ai_writer/      ← shared.schemas만 import 허용
src/image_pipeline/ ← shared.schemas, config만 import 허용
src/naver_publisher/← shared.schemas만 import 허용
src/orchestrator/   ← 모든 service.py import 허용 (유일한 조율자)
src/review_ui/      ← orchestrator.service만 import 허용
src/shared/         ← 외부 의존 없음 (기반 모듈)
```

### 코드 스타일
- **Python 3.11+ 문법** 사용 (`match`, `X | Y` 타입 힌트 등)
- **`from __future__ import annotations`** 모든 파일 첫 줄
- **Pydantic v2** API 사용 (`.model_dump()`, `.model_validate()` 등)
- 함수에 타입 힌트 필수
- 주석은 한국어로 (사용자가 한국인)

### 환경 변수
- **절대 하드코딩 금지** — `src/config.py`의 `settings` 객체만 사용
- `.env` 파일은 `.gitignore`에 포함됨 — 커밋 금지

### 파일 생성 규칙
- 새 모듈 추가 시: `__init__.py`, `service.py`, `router.py` 3파일 구성
- 새 라우터는 `src/main.py`에 `include_router()` 추가 필요
- 새 스키마는 `src/shared/schemas.py`에 추가

### 네이버 자동화 주의
- `src/naver_publisher/` 관련 작업 시 ToS 위험 항상 주석으로 명시
- Playwright 자동화 코드에는 반드시 `# ToS 위험: ...` 주석 추가

## 작업 시작 전 체크리스트
1. `uvicorn src.main:app --reload` 실행 확인
2. `GET /api/health` → 200 응답 확인
3. 내 모듈 경로 외 파일 수정 최소화
4. `src/shared/schemas.py` 변경 시 팀/에이전트에 알리기

## 빠른 참조

| 작업 | 명령 |
|---|---|
| 서버 시작 | `uvicorn src.main:app --reload` |
| 패키지 설치 | `pip install -r requirements.txt` |
| API 문서 | `http://localhost:8000/docs` |
| 헬스체크 | `curl http://localhost:8000/api/health` |
| Docker 실행 | `docker-compose up --build` |
