@echo off
setlocal

echo ============================================================
echo  CRYPTO TRACKER - SIMULATION DEMO (Windows)
echo  Scripted BTC drop + ETH spike, ~60 seconds, no API needed
echo ============================================================

if not exist ".venv" (
    echo ERROR: Run setup.bat first!
    pause & exit /b 1
)

REM Make sure Kafka is up
echo Starting/checking Docker infrastructure...
docker compose up -d >nul 2>&1
timeout /t 3 /nobreak >nul

REM Create sim topic if needed
powershell -ExecutionPolicy Bypass -File scripts\create_topic.ps1 -TopicName crypto-prices-sim >nul 2>&1

echo.
echo Running end-to-end simulation (~60 seconds)...
echo Watch this window for BTCUSDT DROP and ETHUSDT SPIKE alerts.
echo (Also open http://localhost:8080 to see messages in Kafka UI)
echo.

.venv\Scripts\python scripts\e2e_check.py

echo.
if errorlevel 1 (
    echo DEMO FAILED - see output above.
) else (
    echo DEMO PASSED! Check alerts-demo.log for the alert email log.
)
pause
