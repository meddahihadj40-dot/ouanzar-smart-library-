#!/bin/sh
# Raspberry Pi: start the server first, then run this from the desktop session.
BROWSER=$(command -v chromium-browser || command -v chromium)
exec "$BROWSER" --kiosk --noerrdialogs --disable-infobars "http://127.0.0.1:8000/#robot"
