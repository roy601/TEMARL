$ErrorActionPreference = 'Stop'
$repoDir = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$pilotPython = Join-Path $repoDir '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $pilotPython)) { throw "PC2 .venv Python missing: $pilotPython" }
Set-Location -LiteralPath $repoDir
$env:PILOT_THREADS = '1'
& $pilotPython -c "import sys, torch; print(sys.executable); print(torch.__version__); assert torch.cuda.is_available(), 'CUDA unavailable; activate/install the original PC2 PyTorch stack'"
if ($LASTEXITCODE -ne 0) { throw 'CUDA check failed.' }
$pilotScript = Join-Path $PSScriptRoot 'run_selection.py'
foreach ($stage in @('selftest','preflight','smoke','run','verify')) {
    Write-Host "`n>>> S6 CHECKPOINT SELECTION PILOT: $stage" -ForegroundColor Cyan
    $stageArguments = @($stage, '--device', 'cuda')
    if ($stage -eq 'run') { $stageArguments += @('--workers', '4') }
    if ($stage -eq 'verify') { $stageArguments += '--require-actor' }
    & $pilotPython -u $pilotScript @stageArguments
    if ($LASTEXITCODE -ne 0) { throw "Stopped at $stage. Keep results and rerun after resolving the reported error." }
}
Write-Host "`nALL 10 TRAINING CELLS AND BOTH SELECTIONS VERIFIED." -ForegroundColor Green
Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'results\SUMMARY.md')
