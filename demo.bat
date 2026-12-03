@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo  CRYPTO TRACKER - SIMULATION DEMO (Windows)
echo  Scripted BTC drop + ETH spike, ~60 seconds, no API needed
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

REM -- Create sim topic if needed --
echo Checking Kafka simulation topic...
powershell -ExecutionPolicy Bypass -File scripts\create_topic.ps1 -TopicName crypto-prices-sim >nul 2>&1

echo.
echo Running end-to-end simulation (~60 seconds)...
echo Watch this window for BTCUSDT DROP and ETHUSDT SPIKE alerts.
echo (Also open http://localhost:8085 to see messages in Kafka UI)
echo.

.venv\Scripts\python scripts\e2e_check.py

echo.
if errorlevel 1 (
    echo DEMO FAILED - see output above.
) else (
    echo DEMO PASSED! Check alerts-demo.log for the alert email log.
)
pause
