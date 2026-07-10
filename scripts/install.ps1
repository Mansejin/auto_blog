# auto_blog 로컬 개발 환경 설치 (Windows PowerShell)
# 사용: .\scripts\install.ps1

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot\..

Write-Host "==> Python 버전 확인"
python --version

if (-not (Test-Path ".venv")) {
    Write-Host "==> 가상환경 생성 (.venv)"
    python -m venv .venv
}

Write-Host "==> 가상환경 활성화"
& .\.venv\Scripts\Activate.ps1

Write-Host "==> 패키지 설치 (pip install -e .)"
python -m pip install --upgrade pip
pip install -e .

if (-not (Test-Path ".env")) {
    Write-Host "==> .env 생성 (.env.example 복사)"
    Copy-Item .env.example .env
    Write-Host "    .env 파일을 열어 GEMINI_API_KEY 를 입력하세요."
}

Write-Host ""
Write-Host "완료! 서버 실행:"
Write-Host "  .\.venv\Scripts\Activate.ps1"
Write-Host "  uvicorn src.main:app --reload --host 0.0.0.0 --port 8000"
