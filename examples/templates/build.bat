@echo off
setlocal
rem Build the template launcher with PyInstaller: onedir output, never onefile.
set "PYTHON=E:\Eric\venv_python\venv_someDemo\Scripts\python.exe"
if not exist "%PYTHON%" set "PYTHON=python"
pushd "%~dp0"
"%PYTHON%" -m PyInstaller --noconfirm --clean --distpath "dist" --workpath "build" "templates.spec"
if errorlevel 1 (
  echo Build failed.
  popd
  exit /b 1
)
echo Build finished: %~dp0dist\PulseWidgetsTemplates\PulseWidgetsTemplates.exe
popd
endlocal
