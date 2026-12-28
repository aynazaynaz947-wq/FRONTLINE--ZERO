@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe py -3.12 -m venv .venv || goto error
.venv\Scripts\python.exe -m pip install -q -r requirements.txt || goto error
.venv\Scripts\python.exe main.py || goto error
exit /b
:error
echo.
echo ERROR - take a screenshot of this window.
pause
