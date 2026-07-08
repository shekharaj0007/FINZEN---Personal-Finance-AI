Write-Host "Starting FinZen Application..." -ForegroundColor Green
Write-Host ""

# Start Backend Server
Write-Host "Starting Backend Server..." -ForegroundColor Yellow
Set-Location backend

# Create virtual environment if it doesn't exist
if (-not (Test-Path "venv")) {
    python -m venv venv
}

# Activate virtual environment and install dependencies
& venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Start backend server in new window
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PWD'; & venv\Scripts\Activate.ps1; python app.py" -WindowStyle Normal

# Start Frontend Server
Write-Host "Starting Frontend Server..." -ForegroundColor Yellow
Set-Location ..\frontend

# Install npm dependencies
npm install

# Start frontend server in new window
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PWD'; npm start" -WindowStyle Normal

Write-Host ""
Write-Host "Both servers are starting..." -ForegroundColor Green
Write-Host "Backend will be available at: http://localhost:5000" -ForegroundColor Cyan
Write-Host "Frontend will be available at: http://localhost:3000" -ForegroundColor Cyan
Write-Host ""
Write-Host "Press any key to exit this script (servers will continue running)" -ForegroundColor Yellow
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown") 