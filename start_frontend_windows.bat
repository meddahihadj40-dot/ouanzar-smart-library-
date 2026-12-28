@echo off
cd /d "%~dp0"
cd web
py -m http.server 5500 --bind 127.0.0.1
pause
