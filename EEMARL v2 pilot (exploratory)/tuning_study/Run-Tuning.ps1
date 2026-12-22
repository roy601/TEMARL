# Tuning study (PROTOCOL.md 1.0, frozen 2026-12-23): strict IPPO vs MAPPO_CF_silent with equal tuning.
# Stage A (144 cells) and stage B (72 cells) on development data only (training and select runs of MF1 and MF4);
# no held-out run is read. Then the tuned configuration of each arm -> results/tuning/TUNED.md.
# The confirmation stage (held-out runs) is NOT run here: it needs a separate instruction.
# Needs a CUDA GPU and runs on ONE computer (results/tuning/TUNING_HOST.json refuses a second one).
# Paste again after any stop: finished encoders and cells are kept.
#   .\Run-Tuning.ps1               PC 2 (4 workers: more CUDA processes can hit its Windows memory commit limit)
param([int]$Workers = 4)
$ErrorActionPreference = 'Stop'
$repoDir = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
Set-Location -LiteralPath $repoDir
$py = Join-Path $repoDir '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $py)) { $py = 'python' }
$env:PILOT_THREADS = '1'
$env:PYTHONIOENCODING = 'utf-8'
& $py -c "import torch; assert torch.cuda.is_available(), 'CUDA not available in this Python'; print(torch.__version__, torch.cuda.get_device_name(0))"
if ($LASTEXITCODE -ne 0) { throw 'CUDA check failed.' }
$cli = Join-Path $PSScriptRoot 'tune.py'
function Step([string[]]$a) {
    Write-Host "`n>>> TUNING STUDY: $($a -join ' ')" -ForegroundColor Cyan
    & $py -u $cli @a
    if ($LASTEXITCODE -ne 0) { throw "Stopped at: $($a[0]). Nothing is lost; fix the reported error and paste the command again." }
}
$enc = [Math]::Min(4, $Workers)
Step @('selftest', '--workers', '6')
Step @('smoke', '--device', 'cuda')
Step @('encoders', '--device', 'cuda', '--workers', "$enc")
Step @('stage-a', '--device', 'cuda', '--workers', "$Workers")
Step @('stage-b', '--device', 'cuda', '--workers', "$Workers")
Step @('summary')
Step @('verify')
Write-Host "`nTUNING STAGES A AND B COMPLETE. No held-out run was read. Push the results, then paste results/tuning/TUNED.md." -ForegroundColor Green
