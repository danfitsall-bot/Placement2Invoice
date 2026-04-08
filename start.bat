@echo off
echo ============================================
echo   Placement2Invoice
echo ============================================
echo.

REM Check if .env exists
if not exist "backend\.env" (
    echo ERROR: backend\.env not found!
    echo.
    echo Please copy backend\.env.example to backend\.env
    echo and fill in your Xero and Gmail credentials.
    echo.
    pause
    exit /b 1
)

REM Start backend
echo [1/2] Starting backend (FastAPI on port 8000)...
start "P2I Backend" cmd /k "cd /d %~dp0backend && venv\Scripts\activate && uvicorn app.main:app --reload --port 8000"

REM Wait for backend to boot
timeout /t 3 /nobreak >nul

REM Start frontend
echo [2/2] Starting frontend (React on port 5173)...
start "P2I Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"

echo.
echo ============================================
echo  Both servers are starting up...
echo  Open http://localhost:5173 in your browser
echo  (wait about 10 seconds for first load)
echo ============================================
echo.
pause
