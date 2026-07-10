# 네이버 IT 리뷰 블로그 자동화 — 개발 로드맵

> **스택**: Python 3.11 · FastAPI · SQLite/SQLModel · Playwright · OpenAI-compatible LLM  
> **배포**: 자체 서버 (Docker Compose + Nginx)  
> **이미지**: 사용자 직접 촬영 제품 사진 (AI 생성 없음)

---

## 1. 콘텐츠 전략 (IT 리뷰 구조)

### 표준 포스트 구조
```
제목: [실사용 리뷰] {제품명} — {핵심 키워드} 완벽 분석
│
├── 도입부        — 왜 이 제품인가, 구매 배경
├── 스펙 요약표   — 핵심 스펙 표 형식
├── 장점 3가지    — 실사용 기반, 사진 첨부
├── 단점 / 아쉬운 점 — 솔직하게 (신뢰도 상승)
├── 경쟁 제품 비교 — 가격/성능 포지셔닝
├── 구매 추천 대상 — "이런 분께 추천"
└── 메타 정보      — 태그, SEO 설명
```

### SEO 키워드 전략
- **주요 키워드**: 제품명 + 카테고리 (예: "아이폰 16 Pro 리뷰")
- **롱테일**: "아이폰 16 Pro 카메라 단점", "아이폰 16 Pro vs 갤럭시 S25"
- **네이버 최적화**: 제목 50자 이내, 본문 1,500자 이상, 이미지 alt 텍스트 포함

---

## 2. 콘텐츠 파이프라인 아키텍처

```
[주제 발굴]          [조사]             [작성]
 Topic Engine   →  Research API   →  AI Writer
    │                  │                │
    │             DataLab 트렌드     LLM 초안 생성
    │             경쟁 분석          섹션 구조화
    │                  │                │
                  [사용자 개입 1]   [사용자 개입 2]
                  키워드 확정       초안 리뷰/수정
                       │                │
                  [이미지 처리]    [SEO 정제]
                  Image Pipeline → AI Writer
                  EXIF 제거          태그, 메타
                  리사이즈/WEBP       최종 확인
                       │                │
                  [게시 대기열]   [게시 승인]
                  Orchestrator  → User Approve
                       │
                  [네이버 게시]
                  Naver Publisher
                  (수동/자동화)
```

---

## 3. 시스템 구성 (병렬 작업 가능)

### 시스템 A: Topic Engine (`src/topic_engine/`)
- 네이버 DataLab API로 검색량 트렌드 수집
- 블로그/쇼핑 검색 결과 크롤링으로 경쟁 분석
- 카테고리별 키워드 클러스터링
- **독립도**: 완전 독립 (다른 모듈 의존 없음)

### 시스템 B: AI Writer (`src/ai_writer/`)
- OpenAI-compatible LLM 호출
- IT 리뷰 전용 프롬프트 템플릿 관리
- 섹션별 분할 생성 (토큰 한도 우회)
- SEO 자동 최적화 (키워드 밀도, 헤딩 구조)
- **독립도**: shared.schemas 의존 (Topic Engine 결과 입력)

### 시스템 C: Image Pipeline (`src/image_pipeline/`)
- 사용자 촬영 사진 업로드/수신
- EXIF 메타데이터 제거 (GPS, 기기 정보 보호)
- 리사이즈 (1920px), WEBP 변환, 품질 최적화
- alt 텍스트 / 캡션 생성 지원
- **독립도**: 완전 독립 (잡 ID만 필요)

### 시스템 D: Naver Publisher (`src/naver_publisher/`)
- **현재**: HTML 내보내기 (수동 복붙)
- **향후**: Playwright 브라우저 자동화
- 로그인 세션 관리, 에디터 폼 조작
- **독립도**: Draft 스키마 의존, Orchestrator에서 호출

### 시스템 E: Orchestrator (`src/orchestrator/`)
- 전체 파이프라인 상태 관리 (FSM)
- APScheduler 정기 실행
- 실패 재시도, 알림
- **독립도**: 모든 시스템의 진입점

### 시스템 F: Review UI (`src/review_ui/`)
- Jinja2 기반 웹 대시보드
- 초안 리뷰, 이미지 확인, 게시 승인
- **독립도**: Orchestrator API 소비

### 시스템 G: Shared (`src/shared/`)
- Pydantic 스키마 (계약)
- DB 세션, 공통 유틸
- **독립도**: 모든 모듈의 기반 (먼저 완성 필요)

---

## 4. 기술 스택 선택 근거

| 항목 | 선택 | 이유 |
|---|---|---|
| 언어 | Python 3.11 | AI/ML 생태계, Pillow, Playwright 지원 |
| 웹 프레임워크 | FastAPI | 비동기, 자동 API 문서, Pydantic 통합 |
| DB | SQLite + SQLModel | 자체 서버 단일 인스턴스에 충분 |
| AI | OpenAI-compatible | GPT-4o-mini 또는 로컬 LLM 교체 가능 |
| 브라우저 자동화 | Playwright | 네이버 로그인/에디터 조작 |
| 이미지 처리 | Pillow + piexif | 리사이즈, EXIF 제거 |
| 스케줄러 | APScheduler | 정기 포스팅, 경량 |
| 배포 | Docker Compose | 자체 서버, 재현 가능한 환경 |
| UI | Jinja2 | 서버 사이드 렌더링, 의존성 최소화 |

---

## 5. 위험 요소 및 컴플라이언스

### 네이버 ToS 위험
- 네이버는 공식 블로그 API를 외부에 제공하지 않음
- 브라우저 자동화 게시는 네이버 이용약관 위반 가능
- **권장**: 초안 자동 생성 → 사람이 직접 게시 (반자동화)
- **주의**: 자동화 감지 시 계정 정지 가능

### AI 생성 콘텐츠 공시
- 네이버 블로그 AI 생성 콘텐츠 표시 권고 (2024~)
- 포스팅 하단에 "AI 보조 작성" 고지 고려

### 이미지 저작권
- 제품 사진: 사용자 직접 촬영 → 문제 없음
- 브랜드 로고/공식 이미지 사용 시 출처 표기 필요

### 개인정보
- EXIF GPS 정보 자동 제거 (구현됨)
- 사용자 자격증명은 .env에만, 절대 커밋 금지

---

## 6. 마일스톤

### MVP (1~2주)
- [ ] FastAPI 서버 로컬 실행 (`uvicorn` + `/health` 응답)
- [ ] AI Writer: OPENAI_API_KEY 설정 → 실제 초안 생성
- [ ] Image Pipeline: 사진 업로드 → EXIF 제거 → WEBP 저장
- [ ] Review UI: 대시보드에서 초안 확인
- [ ] HTML 내보내기로 수동 네이버 게시

**Exit Criteria**: 키워드 입력 → 초안 확인 → HTML 복붙 게시 플로우 작동

### v1.0 (3~4주)
- [ ] Topic Engine: 네이버 DataLab API 연동
- [ ] AI Writer: 카테고리별 프롬프트 템플릿 완성
- [ ] Image Pipeline: LLM alt 텍스트 자동 생성
- [ ] DB 영속화 (SQLite, 재시작 후 데이터 유지)
- [ ] Docker 배포 + Nginx HTTPS

**Exit Criteria**: 서버에서 안정적으로 운영, 주 3회 이상 포스팅 가능

### v2.0 (5~8주)
- [ ] Naver Publisher: Playwright 자동 게시 (ToS 주의)
- [ ] APScheduler: 정기 자동 파이프라인
- [ ] 게시 후 통계 수집 (조회수, 댓글)
- [ ] 성과 기반 키워드 전략 자동 조정

---

## 7. 병렬 작업 의존성 맵

```
[반드시 먼저]          [병렬 가능]           [나중에]
shared/schemas  →  topic_engine        → orchestrator
                →  ai_writer (stub OK)  → review_ui (API 소비)
                →  image_pipeline      → naver_publisher
                                          (수동 내보내기 → 자동화)
```

**즉시 병렬 시작 가능한 작업**:
1. Topic Engine 조사/크롤링 로직
2. AI Writer 프롬프트 템플릿 개선
3. Image Pipeline 품질 체크 로직
4. Review UI 디자인 개선
