# Efficiently start both Flask backend and React frontend in the same terminal using PowerShell jobs

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $scriptDir

$venvPython = Join-Path $scriptDir ".venv\Scripts\python.exe"

Write-Host "Starting Flask backend in a new PowerShell window..."
Start-Process powershell -ArgumentList "-NoExit", "-Command", ".venv\Scripts\activate; python run.py"

Write-Host "Starting React frontend (Vite) in this window..."
Set-Location (Join-Path $scriptDir 'frontend')
npm run dev

Write-Host "Both backend and frontend should be running now."
Write-Host "Flask backend is in a new PowerShell window."
Write-Host "React frontend is running in the current window."
