# Auto Blog — 네이버 IT 리뷰 블로그 자동화

> **Python 3.11 · FastAPI · Google Gemini Vision · Pillow · 자체 서버 배포**

사용자가 촬영한 제품 사진을 업로드하면 **Google Gemini**가 사진을 직접 보고 IT 리뷰 초안을 작성합니다. 사용자가 초안을 검토·승인한 뒤 네이버 블로그에 게시하는 반자동화 시스템입니다.

---

## 아키텍처 개요

```mermaid
graph LR
    A[Topic Engine<br/>키워드 조사] --> E[Orchestrator<br/>파이프라인 조율]
    B[AI Writer<br/>초안 생성] --> E
    C[Image Pipeline<br/>사진 처리] --> E
    E --> F[Review UI<br/>대시보드]
    F -->|승인| G[Naver Publisher<br/>게시]
    H[shared/schemas.py<br/>공유 계약] -.-> A & B & C & G

    style H fill:#f5f5f5,stroke:#999
    style E fill:#e8f4fd,stroke:#2196f3
```

## 폴더 구조

```
auto_blog/
├── src/
│   ├── main.py              # FastAPI 앱 진입점
│   ├── config.py            # 환경 변수 / 설정
│   ├── shared/
│   │   ├── schemas.py       # ★ 공유 Pydantic 스키마 (계약)
│   │   └── db.py            # DB 세션
│   ├── topic_engine/        # 키워드 조사 / 주제 추천
│   ├── ai_writer/           # LLM 초안 생성
│   ├── image_pipeline/      # 제품 사진 EXIF 제거 / 최적화
│   ├── naver_publisher/     # 네이버 게시 (수동 내보내기 → 자동화)
│   ├── orchestrator/        # 전체 파이프라인 조율
│   ├── review_ui/           # Jinja2 웹 대시보드
│   └── templates/           # HTML 템플릿
├── docs/
│   ├── ROADMAP.md           # 개발 로드맵
│   ├── PARALLEL_WORK.md     # 병렬 작업 가이드
│   └── workstreams/         # 모듈별 작업 지시서
├── pyproject.toml
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── AGENTS.md                # Cursor 에이전트 가이드
```

---

## 빠른 시작 (로컬 개발)

### 1. 환경 설정 (Windows)

**PowerShell 실행 정책 때문에 `.ps1`이 막히면 `install.bat` 사용 (권장):**

```cmd
cd C:\Users\sea36\OneDrive\문서\GitHub\auto_blog
git pull origin main
scripts\install.bat
notepad .env
scripts\run.bat
```

PowerShell에서 직접 (가상환경 활성화 없이):

```powershell
git pull origin main
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\python.exe -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

`install.ps1` 사용 시 (실행 정책 허용된 경우만):

```powershell
.\scripts\install.ps1
```

### 2. 서버 실행

```powershell
uvicorn src.main:app --reload
```

브라우저에서 확인:
- **대시보드**: http://localhost:8000
- **API 문서**: http://localhost:8000/docs
- **헬스체크**: http://localhost:8000/api/health

### 3. 첫 리뷰 잡 만들기

브라우저에서 http://localhost:8000 접속 → 대시보드에서 폼 작성.

또는 API로 직접:
```powershell
# 1. 잡 생성
$body = @{product_name="아이폰 16 Pro"; keyword="아이폰16리뷰"; product_category="스마트폰"} | ConvertTo-Json
$job = Invoke-RestMethod -Uri "http://localhost:8000/api/jobs" -Method Post -Body $body -ContentType "application/json"
$jobId = $job.data.id

# 2. 사진 업로드
curl -X POST "http://localhost:8000/api/jobs/$jobId/images" -F "files=@product.jpg"

# 3. Gemini 초안 생성 (GEMINI_API_KEY 필요)
$gen = @{job_id=$jobId} | ConvertTo-Json
Invoke-RestMethod -Uri "http://localhost:8000/api/generate" -Method Post -Body $gen -ContentType "application/json"
```

---

## NAS / 서버 배포 (Docker)

상세: **[docs/NAS_DEPLOY.md](docs/NAS_DEPLOY.md)** (Synology DSM)

```bash
git clone https://github.com/Mansejin/auto_blog.git
cd auto_blog
cp .env.example .env
# GEMINI_API_KEY, CORS_ORIGINS=http://NAS_IP:8000

mkdir -p data/images && sudo chown -R 1000:1000 data
docker compose up -d --build
```

접속: `http://NAS_IP:8000/`

---

## MVP 플로우

```
1. GET  /              → 대시보드에서 새 잡 생성 폼 작성
2. 제품 사진 업로드    → EXIF 자동 제거 + 저장
3. POST /api/generate  → Gemini가 사진 보고 IT 리뷰 초안 생성
   (GEMINI_API_KEY 필요 — .env에 설정)
4. GET  /jobs/{id}     → 초안 확인 / 편집
5. POST /api/publish/{id}/export → 마크다운 내보내기 → 네이버에 수동 게시
```

---

## 병렬 개발

각 모듈은 독립적으로 개발 가능합니다. 자세한 내용:
- [로드맵](docs/ROADMAP.md)
- [병렬 작업 가이드](docs/PARALLEL_WORK.md)
- [모듈별 작업 지시서](docs/workstreams/)

---

## ⚠️ 네이버 ToS 주의사항

- 네이버 공식 블로그 API 없음 — 브라우저 자동화는 이용약관 위반 가능
- 현재 구현: 수동 HTML 내보내기 → 사용자 직접 게시 (안전)
- Playwright 자동화 개발 시 반드시 ToS 재확인
- AI 생성 콘텐츠 공시 권고 (2024~)
