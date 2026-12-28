@echo off
rem Start the server first (start_windows.bat), then this file. Alt+F4 closes the robot screen.
start msedge --kiosk "http://127.0.0.1:8000/#robot" --edge-kiosk-type=fullscreen --no-first-run
