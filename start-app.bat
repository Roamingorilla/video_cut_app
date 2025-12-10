@echo off
echo.
echo ========================================
echo   YouTube Shorts Generator - Startup
echo ========================================
echo.

REM Get the directory where this script is located
set "PROJECT_ROOT=%~dp0"

echo [1/4] Starting Redis...
start "Redis Server" powershell -NoExit -Command "docker start redis 2>$null; if ($LASTEXITCODE -ne 0) { Write-Host 'Creating new Redis container...' -ForegroundColor Yellow; docker run -d -p 6379:6379 --name redis redis:7-alpine }; Write-Host 'Redis is running!' -ForegroundColor Green; docker logs -f redis"
timeout /t 3 /nobreak >nul

echo [2/4] Starting Backend API...
start "Backend API" powershell -NoExit -Command "cd '%PROJECT_ROOT%backend'; Write-Host 'Backend API Server' -ForegroundColor Green; .\venv\Scripts\activate; uvicorn main:app --reload --host 0.0.0.0 --port 8000"
timeout /t 2 /nobreak >nul

echo [3/4] Starting Celery Worker...
start "Celery Worker" powershell -NoExit -Command "cd '%PROJECT_ROOT%backend'; Write-Host 'Celery Worker' -ForegroundColor Green; .\venv\Scripts\activate; celery -A tasks.celery_app worker --loglevel=info --pool=solo"
timeout /t 2 /nobreak >nul

echo [4/4] Starting Frontend...
start "Frontend Dev Server" powershell -NoExit -Command "cd '%PROJECT_ROOT%frontend'; Write-Host 'Frontend Development Server' -ForegroundColor Green; npm run dev"

echo.
echo ========================================
echo   All services are starting!
echo ========================================
echo.
echo   Frontend:  http://localhost:3000
echo   Backend:   http://localhost:8000
echo   API Docs:  http://localhost:8000/docs
echo.
echo   Note: Wait 10-30 seconds for all services to be ready
echo.
pause
