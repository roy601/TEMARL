$ErrorActionPreference = 'Stop'
$repoDir = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
Set-Location -LiteralPath $repoDir
$py = Join-Path $repoDir '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $py)) { throw 'PC2 .venv Python was not found.' }
$env:PILOT_THREADS = '1'
Write-Host 'CPU workload audit and references; no RL training or GPU required.' -ForegroundColor Cyan
& $py -u (Join-Path $repoDir 'EEMARL v2 pilot (exploratory)\concurrent\test_sim.py')
if ($LASTEXITCODE -ne 0) { throw 'Simulator tests failed.' }
foreach ($stage in @('selftest','plan','run','verify')) {
    Write-Host "`n>>> COORDINATION WORKLOAD: $stage" -ForegroundColor Cyan
    & $py -u (Join-Path $PSScriptRoot 'run_workload.py') $stage
    if ($LASTEXITCODE -ne 0) { throw "Stopped at $stage. Send the output; keep all results." }
}
Write-Host "`nWORKLOAD AUDIT AND COORDINATION REFERENCES COMPLETED AND VERIFIED." -ForegroundColor Green
Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'results\SUMMARY.md')
