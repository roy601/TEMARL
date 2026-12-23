# CasinoLimit transfer of the tuning-study design (PROTOCOL_CL.md, CRITERIA_CL.json).
#   .\Run-CL.ps1 -Workers 12        checks, 50 encoders, 150 training cells (training and select runs only), verify.
#                                   No held-out run is read (apart from the hash-only leakage check in selftest).
#                                   Refuses until FREEZE.json (the study owner's freeze) exists.
#   .\Run-CL.ps1 -Workers 12 -Open  after the training is complete, and only on the study owner's decision: opens the
#                                   held-out runs ONCE (every cell and the references), then the decision
#                                   -> results/CASINOLIMIT.md
# Needs a CUDA GPU and runs on ONE computer (results/CL_HOST.json refuses a second one).
# Paste again after any stop: finished encoders, cells and evaluations are kept.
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
$cli = Join-Path $PSScriptRoot 'cltransfer.py'
function Step([string[]]$a) {
    Write-Host "`n>>> CASINOLIMIT: $($a -join ' ')" -ForegroundColor Cyan
    & $py -u $cli @a
    if ($LASTEXITCODE -ne 0) { throw "Stopped at: $($a[0]). Nothing is lost; fix the reported error and paste the command again." }
}
if (!(Test-Path -LiteralPath (Join-Path $PSScriptRoot 'FREEZE.json'))) {
    throw 'FREEZE.json is missing: the study owner freezes first (python cltransfer.py freeze --approved-on YYYY-MM-DD), then commit, push and pull.'
}
$enc = [Math]::Min(4, $Workers)
if (!$Open) {
    Step @('selftest', '--workers', '4')
    Step @('smoke', '--device', 'cuda')
    Step @('encoders', '--device', 'cuda', '--workers', "$enc")
    Step @('train', '--device', 'cuda', '--workers', "$Workers")
    Step @('verify')
    Write-Host "`nCASINOLIMIT TRAINING COMPLETE. No held-out run was evaluated. Push the results; open only on the study owner's decision (.\Run-CL.ps1 -Open)." -ForegroundColor Green
} else {
    Step @('open', '--device', 'cuda', '--workers', "$Workers", '--confirm-open', 'OPEN-CASINOLIMIT')
    Step @('verify')
    Write-Host "`nCASINOLIMIT OPENED AND DECIDED. Push the results, then paste results/CASINOLIMIT.md." -ForegroundColor Green
}
