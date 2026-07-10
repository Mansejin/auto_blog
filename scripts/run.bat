@echo off
REM auto_blog 서버 실행 (Windows) — install.ps1 실행 후 사용
cd /d "%~dp0.."
call .venv\Scripts\activate.bat
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
