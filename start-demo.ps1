# AIRCE one-command offline demonstration (Windows PowerShell).
# Demo mode: loopback only, isolated database, offline fixture/cassette
# provider, no paid inference, ephemeral identities. Standard mode is
# unchanged; this launcher always selects demo mode.
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location -LiteralPath $repo

foreach ($cmd in @('python', 'npm')) {
  if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) {
    Write-Output "Missing prerequisite: $cmd is required but was not found on PATH."
    exit 1
  }
}

$env:AIRCE_MODE = 'demo'
$env:AIRCE_DEMO_DB = Join-Path ([System.IO.Path]::GetTempPath()) 'airce-demo.sqlite3'
$env:AIRCE_PROVIDER = 'fixture'
$env:AIRCE_AUTHORIZE_PAID_CALLS = ''
if (-not (Test-Path 'frontend/dist/index.html')) {
  Write-Output 'Building frontend (first launch only)...'
  Push-Location frontend
  npm ci
  npm run build
  Pop-Location
}

Write-Output 'Demo diagnostics:'
Write-Output "  AIRCE_MODE=$env:AIRCE_MODE"
Write-Output "  AIRCE_DEMO_DB=$env:AIRCE_DEMO_DB"
Write-Output '  Provider: fixture/offline-recorded, paid inference disabled'
Write-Output 'Starting demo server on http://127.0.0.1:8000/app/ ...'
Start-Process 'http://127.0.0.1:8000/app/'
python -m uvicorn airce.api:app_factory --factory --host 127.0.0.1 --port 8000
