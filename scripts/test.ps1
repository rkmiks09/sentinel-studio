$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
if (!(Test-Path '.venv\Scripts\python.exe')) { throw 'Run scripts\setup.ps1 first.' }
& '.venv\Scripts\python.exe' -m pip install -r requirements-dev.txt
if ($LASTEXITCODE -ne 0) { throw 'Test dependency installation failed.' }
& '.venv\Scripts\python.exe' -m pytest -q
exit $LASTEXITCODE
