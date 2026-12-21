$ErrorActionPreference = 'Stop'
$repoDir = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
Set-Location -LiteralPath $repoDir
$py = Join-Path $repoDir '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $py)) { throw 'PC2 .venv Python missing.' }
$env:PILOT_THREADS = '1'
$script = Join-Path $PSScriptRoot 'run_diagnosis.py'
foreach ($stage in @('selftest','preflight','run','verify')) {
    Write-Host "`n>>> S3 MESSAGE/RESPONSE DIAGNOSIS: $stage" -ForegroundColor Cyan
    & $py -u $script $stage --device cuda
    if ($LASTEXITCODE -ne 0) { throw "Stopped at $stage. Send the output; keep all results." }
}
Write-Host "`nS3 DIAGNOSIS COMPLETED AND VERIFIED. NO TRAINING WAS RUN." -ForegroundColor Green
Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'results\SUMMARY.md')
