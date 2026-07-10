@echo off
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
    echo .venv 가 없습니다. 먼저 scripts\install.bat 를 실행하세요.
    exit /b 1
)
.venv\Scripts\python.exe -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
