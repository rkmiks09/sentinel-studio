@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
 echo Start Sentinel once to install the environment.
 pause
 exit /b 1
)
set /p "BACKUP_PATH=Enter a new full output path ending in .sbackup (no quotes): "
if not defined BACKUP_PATH exit /b 1
.venv\Scripts\python.exe -m sentinel.secure_backup --output "%BACKUP_PATH%"
if errorlevel 1 echo Backup failed. No live data overwritten.
pause
