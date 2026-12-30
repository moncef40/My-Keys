@echo off
cd /d "%~dp0"
python -m pip install -r requirements.txt pyinstaller || (pause & exit /b 1)
python -m PyInstaller --noconsole --onefile --icon app.ico --add-data "app.ico;." --name Mafateeh mafateeh.py || (pause & exit /b 1)
echo Built dist\Mafateeh.exe
pause
