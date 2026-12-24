# CasinoLimit cost-weight variant (EXPLORATORY; README.md).
#   .\Run-CW.ps1 -Workers 12        checks, 150 training cells with the cost weight (training and select runs only),
#                                   verify. Needs the CasinoLimit transfer's encoders (PC 1).
#   .\Run-CW.ps1 -Workers 12 -Open  after training, only on the study owner's word: evaluates on the CasinoLimit
#                                   held-out runs (already opened by the transfer run) -> results/COSTWEIGHT.md
# Paste again after any stop: finished cells and evaluations are kept.
param([int]$Workers = 4, [switch]$Open)
$ErrorActionPreference = 'Stop'
$repoDir = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
Set-Location -LiteralPath $repoDir
$py = Join-Path $repoDir '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $py)) { $py = 'python' }
$env:PILOT_THREADS = '1'
$env:PYTHONIOENCODING = 'utf-8'
& $py -c "import torch; assert torch.cuda.is_available(), 'CUDA not available in this Python'; print(torch.__version__, torch.cuda.get_device_name(0))"
if ($LASTEXITCODE -ne 0) { throw 'CUDA check failed.' }
$cli = Join-Path $PSScriptRoot 'clweight.py'
function Step([string[]]$a) {
    Write-Host "`n>>> CL COST WEIGHT: $($a -join ' ')" -ForegroundColor Cyan
    & $py -u $cli @a
    if ($LASTEXITCODE -ne 0) { throw "Stopped at: $($a[0]). Nothing is lost; fix the reported error and paste the command again." }
}
if (!$Open) {
    Step @('check', '--device', 'cuda')
    Step @('train', '--device', 'cuda', '--workers', "$Workers")
    Step @('verify')
    Write-Host "`nCOST-WEIGHT TRAINING COMPLETE. No held-out run was evaluated. Push the results; evaluate only on the study owner's word (.\Run-CW.ps1 -Open)." -ForegroundColor Green
} else {
    Step @('open', '--device', 'cuda', '--workers', "$Workers", '--confirm-open', 'OPEN-CL-COSTWEIGHT')
    Step @('verify')
    Write-Host "`nCOST-WEIGHT VARIANT EVALUATED. Push the results, then paste results/COSTWEIGHT.md." -ForegroundColor Green
}
