@echo off
setlocal

REM ── 0. Ensure Docker is in PATH ──────────────────────────────
where docker >nul 2>&1
if errorlevel 1 (
    if exist "%LOCALAPPDATA%\Programs\DockerDesktop\resources\bin\docker.exe" (
        set "PATH=%LOCALAPPDATA%\Programs\DockerDesktop\resources\bin;%PATH%"
    ) else if exist "%ProgramFiles%\Docker\Docker\resources\bin\docker.exe" (
        set "PATH=%ProgramFiles%\Docker\Docker\resources\bin;%PATH%"
    )
)

echo ============================================================
echo  CRYPTO TRACKER - FIRST-TIME SETUP (Windows)
echo ============================================================

REM ── 1. Create virtual environment ──────────────────────────
if not exist ".venv" (
    echo [1/5] Creating virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo ERROR: Failed to create venv. Make sure Python 3.11+ is installed.
        pause & exit /b 1
    )
    echo        Done.
) else (
    echo [1/5] Virtual environment already exists, skipping.
)

REM ── 2. Install dependencies ────────────────────────────────
echo [2/5] Installing dependencies...
.venv\Scripts\pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo ERROR: pip install failed.
    pause & exit /b 1
)
echo        Done.

REM ── 3. Copy .env if missing ────────────────────────────────
if not exist ".env" (
    echo [3/5] Creating .env from template...
    copy .env.example .env >nul
    echo        Done. Edit .env to customise settings.
) else (
    echo [3/5] .env already exists, skipping.
)

REM ── 4. Start Docker (Kafka + Kafka UI) ────────────────────
echo [4/5] Starting Docker infrastructure...
docker compose up -d
if errorlevel 1 (
    echo ERROR: docker compose failed. Is Docker Desktop running?
    pause & exit /b 1
)
echo        Waiting for Kafka to be healthy...
timeout /t 5 /nobreak >nul

REM ── 5. Create Kafka topics ─────────────────────────────────
echo [5/5] Creating Kafka topics...
powershell -ExecutionPolicy Bypass -File scripts\create_topic.ps1
powershell -ExecutionPolicy Bypass -File scripts\create_topic.ps1 -TopicName crypto-prices-sim
echo.
echo ============================================================
echo  SETUP COMPLETE!
echo.
echo  Next steps:
echo    Run tests:        test.bat
echo    Simulation demo:  demo.bat
echo    Live Binance:     live.bat
echo    Kafka UI:         http://localhost:8085
echo ============================================================
pause
