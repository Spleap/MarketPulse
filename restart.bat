@echo off
setlocal
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0restart.ps1"
echo.
echo If the browser doesn't open automatically, use: http://localhost:5173/
pause
