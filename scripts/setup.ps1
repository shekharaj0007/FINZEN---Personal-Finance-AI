$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

Write-Host "==> FinZen Production Setup" -ForegroundColor Cyan

if (-not (Test-Path "$Root\backend\.env")) {
    Copy-Item "$Root\backend\.env.example" "$Root\backend\.env"
    Write-Host "Created backend/.env" -ForegroundColor Green
}

Write-Host "==> Installing backend dependencies..." -ForegroundColor Cyan
pip install -r "$Root\backend\requirements.txt" -q

Write-Host "==> Installing frontend dependencies..." -ForegroundColor Cyan
Push-Location "$Root\frontend"
npm install
Pop-Location

Write-Host "==> Training ML categorizer (optional)..." -ForegroundColor Cyan
if (Test-Path "$Root\ml\categorization\train.py") {
    Push-Location "$Root\ml\categorization"
    python train.py 2>$null
    New-Item -ItemType Directory -Force -Path "$Root\backend\app\ml_models" | Out-Null
    if (Test-Path "categorizer_model.joblib") {
        Copy-Item "categorizer_model.joblib" "$Root\backend\app\ml_models\" -Force
        Write-Host "ML model installed" -ForegroundColor Green
    }
    Pop-Location
}

Write-Host ""
Write-Host "Setup complete!" -ForegroundColor Green
Write-Host "  Docker:  docker compose up --build" -ForegroundColor Yellow
Write-Host "  Local:   .\scripts\start.ps1" -ForegroundColor Yellow
