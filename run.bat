@echo off
cd /d "%~dp0"
py -m pip install -r requirements.txt || (pause & exit /b 1)
start "" pyw my_keys.py

