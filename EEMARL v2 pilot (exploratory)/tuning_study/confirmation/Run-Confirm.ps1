# Tuning study 1.0, CONFIRMATION stage (PROTOCOL.md sections 7-8).
#   .\Run-Confirm.ps1           checks, 50 encoders, 250 training cells (training and select runs only), verify.
#                               No held-out run is read.
#   .\Run-Confirm.ps1 -Open     after the training is complete: opens the held-out runs ONCE (evaluations of every cell
#                               and the references), the frozen decision -> results/confirmation/CONFIRMATION.md
# Needs a CUDA GPU and runs on ONE computer (results/confirmation/CONFIRM_HOST.json refuses a second one).
# Paste again after any stop: finished encoders, cells and evaluations are kept.
param([int]$Workers = 4, [switch]$Open)
$ErrorActionPreference = 'Stop'
$repoDir = Split-Path (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent) -Parent
Set-Location -LiteralPath $repoDir
$py = Join-Path $repoDir '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $py)) { $py = 'python' }
$env:PILOT_THREADS = '1'
$env:PYTHONIOENCODING = 'utf-8'
& $py -c "import torch; assert torch.cuda.is_available(), 'CUDA not available in this Python'; print(torch.__version__, torch.cuda.get_device_name(0))"
if ($LASTEXITCODE -ne 0) { throw 'CUDA check failed.' }
$cli = Join-Path $PSScriptRoot 'confirm.py'
function Step([string[]]$a) {
    Write-Host "`n>>> CONFIRMATION: $($a -join ' ')" -ForegroundColor Cyan
    & $py -u $cli @a
    if ($LASTEXITCODE -ne 0) { throw "Stopped at: $($a[0]). Nothing is lost; fix the reported error and paste the command again." }
}
$enc = [Math]::Min(4, $Workers)
if (!$Open) {
    Step @('selftest', '--workers', '4')
    Step @('smoke', '--device', 'cuda')
    Step @('encoders', '--device', 'cuda', '--workers', "$enc")
    Step @('train', '--device', 'cuda', '--workers', "$Workers")
    Step @('verify')
    Write-Host "`nCONFIRMATION TRAINING COMPLETE. No held-out run was read. Push the results; open only on the study owner's decision (.\Run-Confirm.ps1 -Open)." -ForegroundColor Green
} else {
    Step @('open', '--device', 'cuda', '--workers', "$Workers", '--confirm-open', 'OPEN-HELDOUT')
    Step @('verify')
    Write-Host "`nCONFIRMATION OPENED AND DECIDED. Push the results, then paste results/confirmation/CONFIRMATION.md." -ForegroundColor Green
}
