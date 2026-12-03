@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo  CRYPTO TRACKER - LIVE MODE (Windows)
echo  Real-time Binance WebSocket stream with REST fallback
echo ============================================================

REM -- Ensure Docker is in PATH without breaking on Program Files (x86) --
where docker >nul 2>&1 && goto :docker_ok

if exist "%LOCALAPPDATA%\Programs\DockerDesktop\resources\bin\docker.exe" goto :add_user_docker
if exist "%ProgramFiles%\Docker\Docker\resources\bin\docker.exe" goto :add_prog_docker
goto :docker_ok

:add_user_docker
set "PATH=%LOCALAPPDATA%\Programs\DockerDesktop\resources\bin;%PATH%"
goto :docker_ok

:add_prog_docker
set "PATH=%ProgramFiles%\Docker\Docker\resources\bin;%PATH%"
goto :docker_ok

:docker_ok

REM -- Check virtual environment --
if not exist ".venv\Scripts\activate.bat" (
    echo.
    echo ERROR: Virtual environment not found in .venv!
    echo Please run setup.bat first.
    echo.
    pause
    exit /b 1
)

REM -- Make sure Docker infrastructure is running --
echo Checking Docker and Kafka infrastructure...
docker compose up -d >nul 2>&1
if errorlevel 1 (
    echo Stale Kafka state detected. Recovering Kafka cluster...
    docker rm -f kafka kafka-ui >nul 2>&1
    docker compose down -v >nul 2>&1
    docker compose up -d >nul 2>&1
)

REM -- Create live topic if needed --
echo Checking Kafka topic...
powershell -ExecutionPolicy Bypass -File scripts\create_topic.ps1 >nul 2>&1

echo.
echo Opening Consumer in a new window...
start "Crypto Alert Consumer" /D "%~dp0" cmd /k "call .venv\Scripts\activate.bat && python -m crypto_tracker.consumer"

ping 127.0.0.1 -n 2 >nul

echo Opening Web Dashboard server in a new window...
start "Crypto Web Dashboard" /D "%~dp0" cmd /k "call .venv\Scripts\activate.bat && python -m crypto_tracker.web"

ping 127.0.0.1 -n 2 >nul

echo Opening Producer (Binance stream) in a new window...
start "Crypto Price Producer" /D "%~dp0" cmd /k "call .venv\Scripts\activate.bat && python -m crypto_tracker.producer"

ping 127.0.0.1 -n 2 >nul

REM Open browser to the dashboard automatically
start http://localhost:5000

echo.
echo ============================================================
echo  ALL SERVICES STARTED!
echo.
echo  LIVE DASHBOARD:  http://localhost:5000 (opened in browser)
echo  CONSUMER window: Evaluates sliding window & logs alerts
echo  PRODUCER window: Real-time Binance ticker stream
echo  DASHBOARD server:FastAPI + WebSocket broadcast
echo  Kafka UI:        http://localhost:8085
echo  Alert log:       alerts.log (in this folder)
echo.
echo  To stop: Close the service windows or press Ctrl+C / Ctrl+Break
echo ============================================================
pause
