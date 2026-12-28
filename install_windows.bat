@echo off
cd /d "%~dp0"
if not exist .venv py -3 -m venv .venv
if errorlevel 1 (echo Install Python 3.11 or 3.12 64-bit from python.org & pause & exit /b 1)
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (echo Installation failed. & pause & exit /b 1)
if not exist .env copy .env.example .env >nul
echo Done. Edit .env, run create_admin_windows.bat, then start_windows.bat
pause
