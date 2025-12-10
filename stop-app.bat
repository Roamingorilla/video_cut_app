@echo off
echo.
echo ========================================
echo   Stopping YouTube Shorts Generator
echo ========================================
echo.

echo Stopping Redis...
docker stop redis 2>nul
if %errorlevel% equ 0 (
    echo [OK] Redis stopped
) else (
    echo [--] Redis was not running
)

echo.
echo Stopping Backend API (port 8000)...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :8000 ^| findstr LISTENING') do taskkill /F /PID %%a 2>nul
if %errorlevel% equ 0 (
    echo [OK] Backend stopped
) else (
    echo [--] Backend was not running
)

echo.
echo Stopping Frontend (port 3000)...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :3000 ^| findstr LISTENING') do taskkill /F /PID %%a 2>nul
if %errorlevel% equ 0 (
    echo [OK] Frontend stopped
) else (
    echo [--] Frontend was not running
)

echo.
echo Stopping Celery workers...
taskkill /F /IM celery.exe 2>nul
if %errorlevel% equ 0 (
    echo [OK] Celery stopped
) else (
    echo [--] Celery was not running
)

echo.
echo ========================================
echo   All services stopped!
echo ========================================
echo.
pause
