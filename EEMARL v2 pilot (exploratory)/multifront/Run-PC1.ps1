# Multi-front pilot on PC 1. Paste again after any stop: finished encoders and cells are kept.
#   .\Run-PC1.ps1 -Stage small    40 cells (seed 0): does every arm learn?
#   .\Run-PC1.ps1 -Stage main     all 400 cells
#   .\Run-PC1.ps1 -Stage open     the one held-out evaluation, only after the study owner's decision
param([ValidateSet('small', 'main', 'open')][string]$Stage = 'small', [int]$Workers = 12)
$ErrorActionPreference = 'Stop'
$repoDir = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
Set-Location -LiteralPath $repoDir
$py = Join-Path $repoDir '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $py)) { $py = 'python' }
$env:PILOT_THREADS = '1'
$env:PYTHONIOENCODING = 'utf-8'
& $py -c "import torch; assert torch.cuda.is_available(), 'CUDA not available in this Python'; print(torch.__version__, torch.cuda.get_device_name(0))"
if ($LASTEXITCODE -ne 0) { throw 'CUDA check failed.' }
$cli = Join-Path $PSScriptRoot 'multifront.py'
function Step([string[]]$a) {
    Write-Host "`n>>> MULTI-FRONT: $($a -join ' ')" -ForegroundColor Cyan
    & $py -u $cli @a
    if ($LASTEXITCODE -ne 0) { throw "Stopped at: $($a[0]). Nothing is lost; fix the reported error and paste the command again." }
}
if ($Stage -eq 'open') {
    Step @('verify')
    Step @('open-heldout', '--device', 'cuda', '--workers', "$Workers", '--confirm-open', 'SEALED-RUNS')
    Step @('verify')
    return
}
$seeds = if ($Stage -eq 'small') { @('0') } else { @(0..9 | ForEach-Object { "$_" }) }
if ($Stage -eq 'small') {
    Step @('selftest', '--workers', '6')
    Step @('smoke', '--device', 'cuda')
}
Step (@('encoders', '--device', 'cuda', '--workers', '4', '--seeds') + $seeds)
Step (@('preflight', '--device', 'cuda', '--seeds') + $seeds)
Step (@('run', '--device', 'cuda', '--workers', "$Workers", '--seeds') + $seeds)
Step (@('learning', '--seeds') + $seeds)
Step (@('verify', '--seeds') + $seeds)
Write-Host "`nSTAGE '$Stage' COMPLETE. The held-out runs are still sealed." -ForegroundColor Green
