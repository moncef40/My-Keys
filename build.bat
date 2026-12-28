@echo off
cd /d "%~dp0"
py -m pip install -r requirements.txt pyinstaller || (pause & exit /b 1)
py -m PyInstaller --noconsole --onefile --icon app.ico --add-data "app.ico;." --name Mafateeh mafateeh.py || (pause & exit /b 1)
echo Built dist\Mafateeh.exe
pause
