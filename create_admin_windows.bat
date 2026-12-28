@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (echo Run install_windows.bat first. & pause & exit /b 1)
set /p NAME=Admin user name: 
.venv\Scripts\python.exe scripts\manage.py create-user "%NAME%" admin
pause
