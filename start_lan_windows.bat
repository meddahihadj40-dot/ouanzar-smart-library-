@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Run install_windows.bat first. & pause & exit /b 1)
echo WARNING: listening on the whole local network (needed for the ESP32). Use a trusted network only.
cd backend
..\.venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000
pause
