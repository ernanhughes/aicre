# AIRCE local demonstration (PowerShell)
# Fixture provider only. No model traffic, no paid inference.
$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $repo
if (-not $env:AIRCE_DB) { $env:AIRCE_DB = Join-Path $env:TEMP 'airce-demo.sqlite3' }
if (-not $env:AIRCE_EDITOR_TOKEN) { $env:AIRCE_EDITOR_TOKEN = 'e' * 36 }
if (-not $env:AIRCE_REVIEWER_TOKEN) { $env:AIRCE_REVIEWER_TOKEN = 'r' * 36 }
if (-not $env:AIRCE_ANALYST_TOKEN) { $env:AIRCE_ANALYST_TOKEN = 'a' * 36 }
if (-not $env:AIRCE_ADMIN_TOKEN) { $env:AIRCE_ADMIN_TOKEN = 'd' * 36 }
$env:AIRCE_IDENTITIES = (@{
  'demo-editor' = @{ role = 'editor'; token = $env:AIRCE_EDITOR_TOKEN }
  'demo-analyst' = @{ role = 'analyst'; token = $env:AIRCE_ANALYST_TOKEN }
  'demo-reviewer' = @{ role = 'reviewer'; token = $env:AIRCE_REVIEWER_TOKEN }
  'demo-admin' = @{ role = 'admin'; token = $env:AIRCE_ADMIN_TOKEN }
} | ConvertTo-Json -Compress)
Write-Output "AIRCE_DB=$env:AIRCE_DB"
Write-Output "Open http://127.0.0.1:8000/app/ after startup. Frontend build required: cd frontend; npm ci; npm run build"
python -m uvicorn airce.api:app_factory --factory --host 127.0.0.1 --port 8000
