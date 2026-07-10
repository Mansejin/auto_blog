@echo off
setlocal
cd /d "%~dp0.."

echo ==> Python 버전 확인
python --version
if errorlevel 1 (
    echo Python이 PATH에 없습니다. python.org 에서 설치하세요.
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo ==> 가상환경 생성 (.venv)
    python -m venv .venv
)

echo ==> 패키지 설치
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -e .
if errorlevel 1 exit /b 1

if not exist ".env" (
    echo ==> .env 생성
    copy /Y .env.example .env
    echo     .env 파일을 열어 GEMINI_API_KEY 를 입력하세요.
)

echo.
echo 완료! 서버 실행:
echo   scripts\run.bat
echo 또는:
echo   .venv\Scripts\python.exe -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
endlocal
