@echo off
cd /d "%~dp0"
echo Optional local speech setup - public package and model downloads only.
echo No OpenAI API key or credits needed. Allow roughly 2 GB of free disk space.
if not exist .venv\Scripts\python.exe (
  python -m venv .venv
  if errorlevel 1 goto fail
)
.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-voice.txt
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip check
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m sentinel.voice_whisper --setup
if errorlevel 1 goto fail
echo Voice setup complete. Close this window and launch START.cmd.
pause
exit /b 0
:fail
echo Voice setup failed. Review the error above; normal Sentinel still works without this optional feature.
pause
exit /b 1
