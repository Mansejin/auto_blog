# 워크스트림 05 — Orchestrator (파이프라인 조율)

**담당 경로**: `src/orchestrator/`  
**계약 스키마**: `ContentJob` (FSM 상태 관리)  
**독립 실행**: 모든 서비스 import (통합 테스트 필요)

---

## 목표
키워드 → 초안 → 리뷰 → 게시까지 전체 파이프라인의 상태를 관리하고 조율한다.  
사용자 개입 지점(리뷰, 승인)을 명확히 분리하고, 실패 시 재시도 로직을 제공한다.

## 현재 상태
- `create_job()`: 잡 생성 **구현됨**
- `run_pipeline()`: research → draft → reviewing 상태 전이 **구현됨**
- `approve_and_publish()`: 승인 후 게시 호출 **구현됨** (스텁 게시)
- 인메모리 저장소 (재시작 시 데이터 소실)

## 구현해야 할 것

### Phase 1 (MVP)
- [ ] DB 영속화 (SQLModel + SQLite)
  - `ContentJob` 모델 → DB 테이블
  - 재시작 후 잡 복원
- [ ] 잡 상태 API 폴링 (`GET /api/jobs/{id}`) 정상 동작 확인

### Phase 2 (v1.0)
- [ ] APScheduler 통합
  ```python
  from apscheduler.schedulers.asyncio import AsyncIOScheduler
  scheduler = AsyncIOScheduler(timezone="Asia/Seoul")
  scheduler.add_job(run_pending_jobs, "cron", hour=9, minute=0)
  ```
- [ ] 실패 재시도 (최대 3회, exponential backoff)
- [ ] 알림 (텔레그램 Bot API 또는 이메일)

### Phase 3 (v2.0)
- [ ] 동시 실행 제한 (Semaphore로 최대 N개 잡 병렬 실행)
- [ ] 게시 후 통계 수집 스케줄러

## JobStatus FSM (유한 상태 기계)

```
PENDING
  → RESEARCHING (topic engine 시작)
  → DRAFTING (AI writer 시작)
  → REVIEWING (사용자 리뷰 대기)
  → APPROVED (사용자 승인)
  → PUBLISHING (naver publisher 시작)
  → DONE (완료)
  → FAILED (어느 단계에서든 오류 시)
```

## 수락 기준 (MVP)
- `POST /api/jobs/` → 잡 생성 + 파이프라인 백그라운드 실행
- `GET /api/jobs/{id}` → 실시간 상태 확인
- 파이프라인 완료 후 `status: "reviewing"` 상태로 전이

## 테스트 방법
```bash
# 잡 생성
JOB_ID=$(curl -s -X POST http://localhost:8000/api/jobs/ \
  -H "Content-Type: application/json" \
  -d '{"keyword":"갤럭시탭S9리뷰","product_name":"갤럭시탭S9","product_category":"태블릿"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['data']['job_id'])")

# 상태 확인
curl http://localhost:8000/api/jobs/$JOB_ID

# 승인 후 게시
curl -X POST http://localhost:8000/api/jobs/$JOB_ID/approve
```

## 범위 외
- 개별 서비스 비즈니스 로직 — 각 모듈 담당
- UI 렌더링 — Review UI 담당
