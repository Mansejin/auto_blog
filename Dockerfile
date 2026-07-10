# ──────────────────────────────────────────
# 빌드 스테이지
# ──────────────────────────────────────────
FROM python:3.11-slim AS builder

WORKDIR /app

# 시스템 의존성 (Pillow, Playwright 빌드용)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libffi-dev libssl-dev \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
RUN pip install --upgrade pip && \
    pip install --no-cache-dir -e ".[dev]" 2>/dev/null || \
    pip install --no-cache-dir \
        fastapi uvicorn[standard] jinja2 python-multipart \
        pydantic pydantic-settings python-dotenv \
        openai pillow piexif httpx beautifulsoup4 \
        sqlmodel aiosqlite apscheduler rich typer

# ──────────────────────────────────────────
# 런타임 스테이지
# ──────────────────────────────────────────
FROM python:3.11-slim AS runtime

WORKDIR /app

# Playwright 브라우저 (네이버 자동화용, 선택사항)
# RUN pip install playwright && playwright install chromium

COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin
COPY src/ ./src/

# 데이터 디렉터리
RUN mkdir -p data/images data/db

# 비루트 사용자
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
