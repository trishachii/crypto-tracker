@echo off
setlocal

echo ============================================================
echo  CRYPTO TRACKER - LIVE MODE (Windows)
echo  Polls real BTC/ETH/SOL prices from Binance every 5 seconds
echo ============================================================

if not exist ".venv" (
    echo ERROR: Run setup.bat first!
    pause & exit /b 1
)

REM Make sure Kafka is up
echo Starting/checking Docker infrastructure...
docker compose up -d >nul 2>&1
timeout /t 3 /nobreak >nul

REM Create live topic if needed
powershell -ExecutionPolicy Bypass -File scripts\create_topic.ps1 >nul 2>&1

echo.
echo Opening Consumer in a new window...
start "Crypto Alert Consumer" cmd /k ".venv\Scripts\activate && python -m crypto_tracker.consumer"

timeout /t 2 /nobreak >nul

echo Opening Producer (live Binance) in a new window...
start "Crypto Price Producer" cmd /k ".venv\Scripts\activate && python -m crypto_tracker.producer"

echo.
echo ============================================================
echo  Both services started in separate windows!
echo.
echo  CONSUMER window: shows alerts when price moves >= 5%%
echo  PRODUCER window: shows prices fetched every 5 seconds
echo  Kafka UI:        http://localhost:8080
echo  Alert log:       alerts.log (in this folder)
echo.
echo  To stop: press Ctrl+Break in each window (graceful)
echo           or just close the windows
echo ============================================================
pause
