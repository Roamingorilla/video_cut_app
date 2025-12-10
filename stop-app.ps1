# YouTube Shorts Generator - Stop Script
# This script stops all running services

Write-Host "🛑 Stopping YouTube Shorts Generator services..." -ForegroundColor Red
Write-Host ""

# Stop Redis container
Write-Host "Stopping Redis..." -ForegroundColor Yellow
docker stop redis 2>$null
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Redis stopped" -ForegroundColor Green
} else {
    Write-Host "✗ Redis was not running" -ForegroundColor Gray
}

# Kill processes by port
Write-Host ""
Write-Host "Stopping Backend (port 8000)..." -ForegroundColor Yellow
$backend = Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique
if ($backend) {
    Stop-Process -Id $backend -Force
    Write-Host "✓ Backend stopped" -ForegroundColor Green
} else {
    Write-Host "✗ Backend was not running" -ForegroundColor Gray
}

Write-Host ""
Write-Host "Stopping Frontend (port 3000)..." -ForegroundColor Yellow
$frontend = Get-NetTCPConnection -LocalPort 3000 -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique
if ($frontend) {
    Stop-Process -Id $frontend -Force
    Write-Host "✓ Frontend stopped" -ForegroundColor Green
} else {
    Write-Host "✗ Frontend was not running" -ForegroundColor Gray
}

Write-Host ""
Write-Host "Stopping Celery workers..." -ForegroundColor Yellow
$celery = Get-Process -Name "celery" -ErrorAction SilentlyContinue
if ($celery) {
    Stop-Process -Name "celery" -Force
    Write-Host "✓ Celery workers stopped" -ForegroundColor Green
} else {
    Write-Host "✗ No Celery workers running" -ForegroundColor Gray
}

Write-Host ""
Write-Host "✅ All services stopped!" -ForegroundColor Green
Write-Host ""
Write-Host "Press any key to exit..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
