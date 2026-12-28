@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe py -3.12 -m venv .venv || goto error
.venv\Scripts\python.exe -m pip install -q -r requirements.txt pyinstaller || goto error
.venv\Scripts\python.exe -m PyInstaller --noconfirm --windowed --name FrontlineZero --add-data "assets;assets" --collect-all kivy_deps.sdl2 --collect-all kivy_deps.glew --collect-all arabic_reshaper --collect-all bidi main.py || goto error
echo Done: dist\FrontlineZero\FrontlineZero.exe
pause
exit /b
:error
echo ERROR - take a screenshot of this window.
pause
