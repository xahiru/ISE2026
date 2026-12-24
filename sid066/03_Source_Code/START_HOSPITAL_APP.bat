@echo off
title MediCare Hospital Management System
cd /d "%~dp0"

echo ============================================================
echo   Starting the Hospital Management System
echo   The browser will open automatically in a few seconds.
echo   Keep THIS window open while you use the system.
echo   Press Ctrl+C or close this window to stop the server.
echo ============================================================
echo.

start "" cmd /c "timeout /t 3 >nul & start "" http://127.0.0.1:5000"
python run.py

echo.
echo The server has stopped. Press any key to close this window.
pause >nul
