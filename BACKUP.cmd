@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run START.cmd once to prepare the environment.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m sentinel.backup %*
if errorlevel 1 echo Backup or recovery check failed. Review the error above.
pause
