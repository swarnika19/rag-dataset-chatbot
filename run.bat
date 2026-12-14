@echo off
REM One-click launcher for Windows: creates a virtual env, installs packages, starts the app.
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python was not found. Install Python 3.10, 3.11 or 3.12 from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH" during installation.
  pause
  exit /b 1
)
if not exist .venv (
  echo Creating virtual environment...
  python -m venv .venv
)
call .venv\Scripts\activate.bat
if not exist .venv\installed.flag (
  echo Installing dependencies - first time only, this can take several minutes...
  python -m pip install --upgrade pip
  pip install -r requirements.txt
  if errorlevel 1 (
    echo Installation failed. See the error above.
    pause
    exit /b 1
  )
  echo done> .venv\installed.flag
)
if not exist .env copy .env.example .env >nul
echo Starting the chatbot at http://localhost:8501 ...
streamlit run app.py
pause
