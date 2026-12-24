$ErrorActionPreference = 'Stop'
$pilotPython = Join-Path (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent) '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $pilotPython)) { $pilotPython = (Get-Command python -CommandType Application | Select-Object -First 1).Source }
foreach ($stage in @('selftest','preflight','run','verify')) {
    Write-Host "`n>>> CASINOLIMIT SYNTHETIC MISSION $stage" -ForegroundColor Cyan
    & $pilotPython -u (Join-Path $PSScriptRoot 'run_audit.py') $stage
    if ($LASTEXITCODE -ne 0) { throw "Mission audit stopped at $stage. Keep results and send the error." }
}
Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $PSScriptRoot 'results\SUMMARY.md')
Write-Host 'MISSION RULE AUDIT COMPLETED AND FULLY REPLAY-VERIFIED' -ForegroundColor Green
