@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  python -m venv .venv
  if errorlevel 1 goto fail
)
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip check
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m sentinel %*
if errorlevel 1 goto fail
exit /b 0
:fail
echo Launch failed. Review the messages above. See README.md for manual commands.
pause
exit /b 1
