@echo off
echo Starting FinZen Application...
echo.

echo Starting Backend Server...
cd backend
call python -m venv venv
call venv\Scripts\activate
call pip install -r requirements.txt
start "Backend Server" cmd /k "venv\Scripts\activate && python app.py"

echo.
echo Starting Frontend Server...
cd ..\frontend
call npm install
start "Frontend Server" cmd /k "npm start"

echo.
echo Both servers are starting...
echo Backend will be available at: http://localhost:5000
echo Frontend will be available at: http://localhost:3000
echo.
echo Press any key to exit this script (servers will continue running)
pause > nul 