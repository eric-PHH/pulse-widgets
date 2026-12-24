@echo off
setlocal
rem Build the gallery with PyInstaller: onedir output, never onefile.
set "PYTHON=E:\Eric\venv_python\venv_someDemo\Scripts\python.exe"
if not exist "%PYTHON%" set "PYTHON=python"
pushd "%~dp0"
"%PYTHON%" -m PyInstaller --noconfirm --clean --distpath "dist" --workpath "build" "gallery.spec"
if errorlevel 1 (
  echo Build failed.
  popd
  exit /b 1
)
echo Build finished: %~dp0dist\PulseWidgetsGallery\PulseWidgetsGallery.exe
popd
endlocal
