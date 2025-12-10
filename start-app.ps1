# YouTube Shorts Generator - Startup Script
# This script starts all required services in separate terminal windows

Write-Host "🚀 Starting YouTube Shorts Generator..." -ForegroundColor Cyan
Write-Host ""

# Get the script directory (project root)
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path

# Terminal 1: Start Redis (Docker)
Write-Host "📦 Starting Redis..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Write-Host '📦 Redis Server' -ForegroundColor Green; docker start redis; if (`$LASTEXITCODE -ne 0) { Write-Host 'Starting new Redis container...' -ForegroundColor Yellow; docker run -d -p 6379:6379 --name redis redis:7-alpine }; Write-Host 'Redis is running on port 6379' -ForegroundColor Green; docker logs -f redis"

# Wait a bit for Redis to start
Start-Sleep -Seconds 3

# Terminal 2: Start Backend API
Write-Host "🔧 Starting Backend API..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$projectRoot\backend'; Write-Host '🔧 Backend API Server' -ForegroundColor Green; .\venv\Scripts\activate; Write-Host 'Starting Uvicorn on http://localhost:8000...' -ForegroundColor Cyan; uvicorn main:app --reload --host 0.0.0.0 --port 8000"

# Wait a bit for backend to initialize
Start-Sleep -Seconds 2

# Terminal 3: Start Celery Worker
Write-Host "⚙️ Starting Celery Worker..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$projectRoot\backend'; Write-Host '⚙️ Celery Worker' -ForegroundColor Green; .\venv\Scripts\activate; Write-Host 'Starting Celery worker...' -ForegroundColor Cyan; celery -A tasks.celery_app worker --loglevel=info --pool=solo"

# Wait a bit for Celery to initialize
Start-Sleep -Seconds 2

# Terminal 4: Start Frontend
Write-Host "🎨 Starting Frontend..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$projectRoot\frontend'; Write-Host '🎨 Frontend Development Server' -ForegroundColor Green; Write-Host 'Starting Next.js on http://localhost:3000...' -ForegroundColor Cyan; npm run dev"

Write-Host ""
Write-Host "✅ All services are starting!" -ForegroundColor Green
Write-Host ""
Write-Host "📍 Access Points:" -ForegroundColor Cyan
Write-Host "   Frontend:  http://localhost:3000" -ForegroundColor White
Write-Host "   Backend:   http://localhost:8000" -ForegroundColor White
Write-Host "   API Docs:  http://localhost:8000/docs" -ForegroundColor White
Write-Host ""
Write-Host "⚠️  Note: It may take 10-30 seconds for all services to be ready" -ForegroundColor Yellow
Write-Host ""
Write-Host "Press any key to exit this window (services will continue running)..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
