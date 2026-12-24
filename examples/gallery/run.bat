@echo off
setlocal
rem Run the Pulse Widgets gallery using the project virtual environment.
set "PYTHON=E:\Eric\venv_python\venv_someDemo\Scripts\python.exe"
if not exist "%PYTHON%" set "PYTHON=python"
"%PYTHON%" "%~dp0app.py" %*
if errorlevel 1 pause
endlocal
