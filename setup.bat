@echo off
REM ============================================================
REM AutoML Platform - Local Setup Script (Windows)
REM ============================================================

echo ==========================================
echo   AutoML Platform - Local Setup
echo ==========================================

REM Check Python version
for /f "tokens=2" %%a in ('python --version') do set PYTHON_VERSION=%%a
echo Detected Python: %PYTHON_VERSION%

REM Step 1: Upgrade pip
echo.
echo [1/6] Upgrading pip, setuptools, and wheel...
pip install --upgrade pip setuptools wheel

REM Step 2: Create virtual environment
echo.
echo [2/6] Creating virtual environment...
cd backend
python -m venv venv

REM Step 3: Activate virtual environment
echo.
echo [3/6] Activating virtual environment...
call venv\Scripts\activate.bat

REM Step 4: Install dependencies
echo.
echo [4/6] Installing Python dependencies (using pre-built wheels only)...
pip install --prefer-binary -r requirements.txt

REM Step 5: Create environment file
echo.
echo [5/6] Setting up environment...
if not exist .env (
    copy .env.example .env
    echo Created .env file. You can edit it to customize settings.
)

REM Step 6: Initialize database
echo.
echo [6/6] Initializing database...
python -c "from app.db.session import init_db; init_db()"

echo.
echo ==========================================
echo   Setup Complete!
echo ==========================================
echo.
echo To start the backend server:
echo   cd backend
echo   venv\Scripts\activate.bat
echo   uvicorn main:app --reload --host 0.0.0.0 --port 8000
echo.
echo To start the frontend (in a new terminal):
echo   cd frontend
echo   npm install
echo   npm run dev
echo.
echo Then open http://localhost:3000 in your browser.
echo.
pause
