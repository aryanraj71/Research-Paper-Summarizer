@echo off
TITLE Automatic Research Paper Summarizer Launcher
COLOR 0B

echo ==============================================================================
echo   AUTOMATIC RESEARCH PAPER SUMMARIZER & REPORT GENERATION SYSTEM
echo   Academic NLP Project Launcher (Traditional NLP + Deep Learning + GenAI)
echo ==============================================================================
echo.

REM 1. Check Python installation
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH!
    echo Please install Python 3.10+ from https://www.python.org/
    pause
    exit /b 1
)
echo [OK] Python detected.

REM 2. Check Node.js installation
node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Node.js is not installed or not in PATH!
    echo Please install Node.js 18+ from https://nodejs.org/
    pause
    exit /b 1
)
echo [OK] Node.js detected.
echo.

REM 3. Create required runtime directories if missing
if not exist "sample_papers" mkdir sample_papers
if not exist "generated_reports" mkdir generated_reports
if not exist "backend\storage\uploaded_papers" mkdir backend\storage\uploaded_papers
if not exist "backend\storage\reports" mkdir backend\storage\reports

echo ------------------------------------------------------------------------------
echo Starting Backend (FastAPI on http://localhost:8000)...
echo ------------------------------------------------------------------------------
start "AutoResearch - FastAPI Backend (Port 8000)" cmd /k "cd /d "%~dp0backend" && python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"

echo Waiting for backend server initialization...
timeout /t 3 /nobreak >nul

echo ------------------------------------------------------------------------------
echo Starting Frontend (React + Vite on http://localhost:5173)...
echo ------------------------------------------------------------------------------
start "AutoResearch - React Frontend (Port 5173)" cmd /k "cd /d "%~dp0frontend" && npm run dev"

echo Waiting for frontend compilation...
timeout /t 4 /nobreak >nul

echo Opening browser at http://localhost:5173 ...
start http://localhost:5173

echo.
echo ==============================================================================
echo   APPLICATION STARTED SUCCESSFULLY!
echo ==============================================================================
echo   - Frontend: http://localhost:5173
echo   - Backend API: http://localhost:8000
echo   - API Interactive Docs: http://localhost:8000/docs
echo.
echo   Sample papers for immediate testing are in:
echo   %~dp0sample_papers\
echo.
echo   Press any key to exit this launcher window (servers will remain active).
echo ==============================================================================
pause >nul
