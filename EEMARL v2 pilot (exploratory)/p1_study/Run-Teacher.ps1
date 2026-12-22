# P1 study, pilot 2: the goal-answer teacher. 24 cells: MAPPO_CF, MAPPO_CF_T, IPPO, IPPO_T x MF1/MF4 x seeds 100-102,
# then the rule written before the run (TEACHER_PROTOCOL.json). Development data only; no held-out run is read.
# Needs a CUDA GPU and the step 5 pilot encoders, so it runs on the pilot computer (PC 2);
# results/teacher/TEACHER_HOST.json refuses a second computer. Paste again after any stop: finished cells are kept.
#   .\Run-Teacher.ps1               PC 2 (4 workers: more CUDA processes can hit its Windows memory commit limit)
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
Step @('teacher-smoke', '--device', 'cuda')
Step @('pilot-encoders', '--device', 'cuda', '--workers', "$enc")
Step @('teacher', '--device', 'cuda', '--workers', "$Workers")
Step @('teacher-summary')
Step @('verify')
Write-Host "`nTEACHER PILOT COMPLETE. No held-out run was read. Push the results, then paste results/teacher/TEACHER_DECISION.md." -ForegroundColor Green
