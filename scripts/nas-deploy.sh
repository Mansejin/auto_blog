#!/usr/bin/env bash
# NAS SSH에서 실행: bash scripts/nas-deploy.sh
set -euo pipefail
cd "$(dirname "$0")/.."

echo "==> auto_blog NAS 배포"

if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "!! .env 생성됨 — GEMINI_API_KEY 를 반드시 수정하세요"
fi

mkdir -p data/images
if command -v chown &>/dev/null; then
  chown -R 1000:1000 data 2>/dev/null || sudo chown -R 1000:1000 data || true
fi

docker compose up -d --build
docker compose ps

echo ""
echo "접속: http://$(hostname -I 2>/dev/null | awk '{print $1}'):${APP_PUBLISH_PORT:-8000}/"
echo "헬스: http://127.0.0.1:8000/api/health"
