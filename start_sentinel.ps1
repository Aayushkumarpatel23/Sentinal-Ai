# SENTINEL AI - Windows PowerShell Launcher
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $Root "backend"
$FrontendDir = Join-Path $Root "frontend"
$CfgDir = Join-Path $Root "models\ultralytics_cfg"

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "           SENTINEL AI // SYSTEM LAUNCHER                 " -ForegroundColor Green
Write-Host "==========================================================" -ForegroundColor Cyan

Write-Host "`n[1/2] Starting SENTINEL AI Backend on http://localhost:8000 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "`$env:YOLO_CONFIG_DIR='$CfgDir'; cd '$BackendDir'; uvicorn app.main:app --host 0.0.0.0 --port 8000"

Start-Sleep -Seconds 3

Write-Host "[2/2] Starting SENTINEL AI Frontend on http://localhost:5173 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$FrontendDir'; cmd /c 'npm run dev'"

Write-Host "`n>>> SENTINEL AI is running!" -ForegroundColor Green
Write-Host ">>> Open http://localhost:5173 in your browser." -ForegroundColor White
Write-Host ">>> Login: +91 9999999999  |  Password: Sentinel@2026" -ForegroundColor Yellow
Write-Host "==========================================================" -ForegroundColor Cyan
