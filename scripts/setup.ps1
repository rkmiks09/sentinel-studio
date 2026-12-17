$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
python --version
if ($LASTEXITCODE -ne 0) { throw 'Python 3.11+ is required.' }
if (!(Test-Path '.venv\Scripts\python.exe')) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Virtual environment creation failed.' }
}
& '.venv\Scripts\python.exe' -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
Write-Host 'Setup complete. Run .\scripts\start.ps1 next.'
