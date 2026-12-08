@echo off
cd /d "%~dp0"
start "" /B pyw -3 upscayl_server.py
timeout /t 2 /nobreak >nul
start "" http://127.0.0.1:8765/
