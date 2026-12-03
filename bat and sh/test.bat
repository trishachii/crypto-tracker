@echo off
setlocal

echo ============================================================
echo  CRYPTO TRACKER - RUN TESTS (Windows)
echo ============================================================

if not exist ".venv" (
    echo ERROR: Run setup.bat first!
    pause & exit /b 1
)

echo Running 108 unit tests...
echo.
.venv\Scripts\pytest -v --tb=short
echo.
if errorlevel 1 (
    echo SOME TESTS FAILED - see output above.
) else (
    echo ALL TESTS PASSED!
)
pause
