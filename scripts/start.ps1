$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
if (!(Test-Path '.venv\Scripts\python.exe')) { throw 'Run scripts\setup.ps1 first.' }
& '.venv\Scripts\python.exe' -m sentinel
