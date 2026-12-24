param([int]$Workers = 8)
$ErrorActionPreference = 'Stop'
$repoDir = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$pilotPython = Join-Path $repoDir 'thesis_env\Scripts\python.exe'
if (!(Test-Path -LiteralPath $pilotPython)) { throw 'PC1 thesis_env Python was not found.' }
$env:CUBLAS_WORKSPACE_CONFIG = ':4096:8'
$env:PYTHONIOENCODING = 'utf-8'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
& $pilotPython -u (Join-Path $PSScriptRoot '..\casinolimit_safe_collection\run_audit.py') selftest
if ($LASTEXITCODE -ne 0) { throw 'Safe collection environment tests failed.' }
foreach ($stage in @('selftest','preflight','smoke','run','verify')) {
    Write-Host "`n>>> SAFE COLLECTION TRAINING $stage" -ForegroundColor Cyan
    $stageArgs = @($stage,'--device','cuda')
    if ($stage -eq 'run') { $stageArgs += @('--workers',"$Workers") }
    if ($stage -eq 'verify') { $stageArgs += '--rerun' }
    & $pilotPython -u (Join-Path $PSScriptRoot 'pilot.py') @stageArgs
    if ($LASTEXITCODE -ne 0) { throw "Stopped at $stage. Results and resume checkpoints are retained." }
}
Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $PSScriptRoot 'results\SUMMARY.md')
Write-Host '50-CELL SAFE COLLECTION PILOT COMPLETE AND REPLAY-VERIFIED' -ForegroundColor Green
