# 병렬 작업 가이드 — Cursor 멀티에이전트 운영

이 문서는 여러 Cursor 에이전트(또는 개발자)가 동시에 각 모듈을 작업할 때 충돌 없이 협업하는 방법을 설명합니다.

---

## 모듈 소유권 맵

| 모듈 | 경로 | 외부 의존 | 계약 파일 |
|---|---|---|---|
| Shared / 스키마 | `src/shared/` | 없음 | — (이 자체가 계약) |
| Topic Engine | `src/topic_engine/` | `shared.schemas` | `KeywordResearch` |
| AI Writer | `src/ai_writer/` | `shared.schemas` | `PostDraft`, `ContentJob` |
| Image Pipeline | `src/image_pipeline/` | `shared.schemas`, `config` | `ImageAsset` |
| Naver Publisher | `src/naver_publisher/` | `shared.schemas` | `PublishResult` |
| Orchestrator | `src/orchestrator/` | 모든 서비스 import | `ContentJob` 상태 FSM |
| Review UI | `src/review_ui/` | `orchestrator.service` | HTML/Jinja2 |

---

## 황금 규칙

1. **`src/shared/schemas.py`를 수정하면 반드시 PR(또는 팀 리뷰)** — 이 파일은 모든 모듈의 계약입니다.
2. **모듈 간 직접 import 최소화** — 다른 모듈의 `service.py`를 직접 import하지 마세요. Orchestrator만 허용.
3. **각 모듈은 독립 실행 가능해야 함** — `python -m src.topic_engine.service` 식으로 단독 테스트 가능.
4. **환경 변수는 `src/config.py`에서만** — 모듈 내부에서 `os.getenv()` 직접 호출 금지.

---

## Cursor 에이전트별 작업 분리 방법

### 방법 A: git worktree (권장)
```bash
# 메인 작업
git checkout main

# 에이전트 1: Topic Engine 작업용 브랜치
git worktree add ../auto_blog_topic feature/topic-engine

# 에이전트 2: AI Writer 작업용 브랜치
git worktree add ../auto_blog_writer feature/ai-writer

# 에이전트 3: Image Pipeline 작업용 브랜치
git worktree add ../auto_blog_images feature/image-pipeline
```

각 worktree 폴더에서 별도 Cursor 창을 열면 독립 에이전트로 작업 가능.

### 방법 B: 브랜치 분리 (단일 폴더)
```bash
git checkout -b feature/topic-engine     # 에이전트 1
git checkout -b feature/ai-writer        # 에이전트 2
git checkout -b feature/image-pipeline   # 에이전트 3
```

각 에이전트가 서로 다른 브랜치에서 작업 → PR로 main에 병합.

---

## 각 모듈 독립 실행 방법

```bash
# 가상환경 활성화 (처음 한 번)
python -m venv .venv
.venv\Scripts\activate        # Windows PowerShell
pip install -r requirements.txt

# 전체 서버 실행
uvicorn src.main:app --reload

# 모듈별 스크립트 테스트 (개발 중)
python -c "
import asyncio
from src.topic_engine.service import TopicEngineService
async def main():
    svc = TopicEngineService()
    result = await svc.research_keyword('아이폰 16 리뷰', '아이폰 16 Pro')
    print(result)
asyncio.run(main())
"
```

---

## 충돌 방지 체크리스트

에이전트 작업 시작 전:
- [ ] 현재 브랜치 확인 (`git status`)
- [ ] `src/shared/schemas.py` 변경 없는지 확인
- [ ] 내 모듈 경로(`src/{my_module}/`) 외 파일 수정 금지
- [ ] `src/main.py` 수정 필요 시 Orchestrator 담당자와 조율

에이전트 작업 완료 후:
- [ ] `uvicorn src.main:app --reload` 실행, `/api/health` 200 확인
- [ ] 새 API 엔드포인트가 Swagger(`/docs`)에 표시되는지 확인
- [ ] 기존 테스트 통과 확인

---

## 워크스트림 브리프 목록

각 시스템의 상세 작업 지시는 `docs/workstreams/` 폴더를 참고하세요:

| 파일 | 담당 시스템 |
|---|---|
| `01-topic-engine.md` | 키워드 조사 / 주제 발굴 |
| `02-ai-writer.md` | AI 초안 생성 / 프롬프트 |
| `03-image-pipeline.md` | 사진 처리 / EXIF / 최적화 |
| `04-naver-publisher.md` | 게시 자동화 (수동 내보내기 → Playwright) |
| `05-orchestrator.md` | 파이프라인 상태 관리 / 스케줄러 |
| `06-review-ui.md` | 대시보드 / 리뷰 화면 |
