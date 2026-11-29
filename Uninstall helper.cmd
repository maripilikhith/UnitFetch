@echo off
cd /d "%~dp0"
"%~dp0.tools\runtime\venv\Scripts\python.exe" "%~dp0helper\register.py" --uninstall
pause
