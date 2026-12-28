@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Run install_windows.bat first. & pause & exit /b 1)
start "" cmd /c "timeout /t 4 >nul & start http://127.0.0.1:8000"
cd backend
..\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
pause
