@echo off
setlocal
rem Launch the main-window template launcher (nine shells from docs/templates.json).
set "PYTHON=E:\Eric\venv_python\venv_someDemo\Scripts\python.exe"
if not exist "%PYTHON%" set "PYTHON=python"
"%PYTHON%" "%~dp0app.py" %*
if errorlevel 1 pause
endlocal
