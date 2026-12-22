# P1 study, steps 2 and 5 (the pilot): pilot encoders, goal probes + gate, pilot cells, the pre-written decision.
# Development data only; no held-out run is read. Needs a CUDA GPU, nothing from the multi-front run.
# All of it runs on ONE computer (results/pilot/PILOT_HOST.json refuses a second one).
# Paste again after any stop: finished encoders, probes and cells are kept.
#   .\Run-Pilot.ps1               PC 2 (4 workers: more CUDA processes can hit its Windows memory commit limit)
#   .\Run-Pilot.ps1 -Workers 12   PC 1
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
$cli = Join-Path $PSScriptRoot 'p1.py'
function Step([string[]]$a) {
    Write-Host "`n>>> P1 STUDY: $($a -join ' ')" -ForegroundColor Cyan
    & $py -u $cli @a
    if ($LASTEXITCODE -ne 0) { throw "Stopped at: $($a[0]). Nothing is lost; fix the reported error and paste the command again." }
}
$enc = [Math]::Min(4, $Workers)
Step @('selftest', '--workers', '6')
Step @('smoke', '--device', 'cuda')
Step @('pilot-encoders', '--device', 'cuda', '--workers', "$enc")
Step @('probes', '--part', 'pilot', '--workers', "$Workers")
Step @('pilot', '--device', 'cuda', '--workers', "$Workers")
Step @('pilot-summary')
Step @('verify')
Write-Host "`nP1 STUDY PILOT (STEPS 2 AND 5) COMPLETE. No held-out run was read. Push the results, then paste results/pilot/PILOT_DECISION.md." -ForegroundColor Green
