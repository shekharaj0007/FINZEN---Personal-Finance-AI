$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

Write-Host "==> FinZen Quick Start (SQLite — no Docker needed)" -ForegroundColor Cyan

if (-not (Test-Path "$Root\backend\.env")) {
    Copy-Item "$Root\backend\.env.example" "$Root\backend\.env"
}

Write-Host "==> Installing backend..." -ForegroundColor Cyan
pip install -r "$Root\backend\requirements-local.txt" -q

Write-Host "==> Starting backend on http://localhost:8000 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", @"
cd '$Root\backend'
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
"@

Start-Sleep -Seconds 4

Write-Host "==> Starting frontend on http://localhost:3000 ..." -ForegroundColor Cyan
if (-not (Test-Path "$Root\frontend\node_modules")) {
    Push-Location "$Root\frontend"; npm install; Pop-Location
}
Start-Process powershell -ArgumentList "-NoExit", "-Command", @"
cd '$Root\frontend'
`$env:NEXT_PUBLIC_API_URL = 'http://localhost:8000/api/v1'
npm run dev
"@

Write-Host ""
Write-Host "FinZen started!" -ForegroundColor Green
Write-Host "  Web:  http://localhost:3000" -ForegroundColor Yellow
Write-Host "  API:  http://localhost:8000/docs" -ForegroundColor Yellow
Write-Host "  Demo: demo@finzen.app / finzen123" -ForegroundColor Yellow
