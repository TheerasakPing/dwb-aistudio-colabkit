@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"

where py >nul 2>nul
if not errorlevel 1 (
  set "PYTHON=py -3"
) else (
  set "PYTHON=python"
)

%PYTHON% -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)" >nul 2>nul
if errorlevel 1 goto no_python

if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)" >nul 2>nul
  if errorlevel 1 (
    set "LEGACY_VENV=.venv-legacy-%RANDOM%"
    if exist "!LEGACY_VENV!" goto legacy_collision
    move ".venv" "!LEGACY_VENV!" >nul
    if errorlevel 1 goto failed
  )
)

if not exist ".venv\Scripts\python.exe" (
  %PYTHON% -m venv ".venv"
  if errorlevel 1 goto failed
)

".venv\Scripts\python.exe" -c "import sys; raise SystemExit(0 if sys.version_info >= (3,10) else 1)" >nul 2>nul
if errorlevel 1 goto incompatible_venv

".venv\Scripts\python.exe" -c "import PIL, jsonschema, reportlab" >nul 2>nul
if errorlevel 1 (
  ".venv\Scripts\python.exe" -m pip install -r "requirements.txt"
  if errorlevel 1 goto failed
)

".venv\Scripts\python.exe" "app.py" --workspace "%CD%" --open
if errorlevel 1 goto failed
exit /b 0

:no_python
echo Python 3.10 or newer is required. Install Python and enable the launcher, then try again.
pause
exit /b 1

:legacy_collision
echo Cannot preserve the old .venv because the backup path already exists.
goto failed

:incompatible_venv
echo The .venv interpreter must be Python 3.10 or newer.
goto failed

:failed
echo DWB Colab Kit could not start. Check the error above.
pause
exit /b 1
