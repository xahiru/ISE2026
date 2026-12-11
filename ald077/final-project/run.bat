@echo off
cd /d "%~dp0"
echo Installing requirements...
python -m pip install -r requirements.txt --quiet
echo.
echo QuickBite is starting. Open http://127.0.0.1:5000 in your browser.
echo Press Ctrl+C to stop.

python app.py
pause
