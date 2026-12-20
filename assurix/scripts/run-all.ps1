$env:DEMO_APPROVAL_SECONDS = "30"
# Start ASSURIX: mock tools :9000 + backend :8000 (jobs), frontend :5173.
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path $py)) { Write-Host "Backend venv missing. See docs/INTEGRATION.md setup."; exit 1 }
Start-Job -Name assurix-tools -ScriptBlock {
  param($root, $py)
  Set-Location (Join-Path $root "backend")
  $env:MOCK_TOOLS_DB = "mock_tools.sqlite3"; $env:MOCK_TOOLS_LOG = "tools_log.jsonl"
  & $py -B -m uvicorn mock_server:app --app-dir (Join-Path $root "data\ps2_mock_company\tools") --host 127.0.0.1 --port 9000
} -ArgumentList $root, $py | Out-Null
Start-Job -Name assurix-backend -ScriptBlock {
  param($root, $py)
  Set-Location (Join-Path $root "backend")
  & $py -m uvicorn app.main:app --host 127.0.0.1 --port 8000
} -ArgumentList $root, $py | Out-Null
Write-Host "Mock tools :9000 and backend :8000 started as jobs. Frontend on http://localhost:5173"
Write-Host "After Ctrl+C: Get-Job | Stop-Job; Get-Job | Remove-Job"
Set-Location (Join-Path $root "frontend")
npm run dev
