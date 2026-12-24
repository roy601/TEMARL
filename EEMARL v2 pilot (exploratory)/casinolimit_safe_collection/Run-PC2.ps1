$ErrorActionPreference = 'Stop'
$pilotPython = Join-Path (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent) '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $pilotPython)) { $pilotPython = (Get-Command python -CommandType Application | Select-Object -First 1).Source }
foreach ($stage in @('selftest','preflight','run','verify')) {
    Write-Host "`n>>> CASINOLIMIT SAFE COLLECTION $stage" -ForegroundColor Cyan
    & $pilotPython -u (Join-Path $PSScriptRoot 'run_audit.py') $stage
    if ($LASTEXITCODE -ne 0) { throw "Safe collection audit stopped at $stage." }
}
Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $PSScriptRoot 'results\SUMMARY.md')
