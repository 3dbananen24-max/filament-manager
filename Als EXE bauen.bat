@echo off
cd /d "%~dp0"
echo Baue Filament-Manager.exe ...
python -m pip install --upgrade pyinstaller
python -m PyInstaller --onefile --windowed --icon filament.ico --add-data "assets;assets" --name Filament-Manager filament_manager.py
copy /Y filament.ico dist\ >nul
echo.
echo Fertig! Die EXE liegt im Ordner "dist".
pause
