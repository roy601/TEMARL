# EEMARL v3 replay check of the counterfactual credit's value part (written for PC 2, 2026-12-29; development data
# only; PLAN.md section 5.10). Needs the Stage 3b starts of the 0.3 run on this computer (results\stage3b_<Tag>\...\
# actor.pt) and 0.3's cells (results\stage4_v03_<Tag>, in git).
# 1. Monte Carlo selftest (the forward play never changes the check rollout; deterministic)     ~1 min
# 2. 4 jobs in parallel: mappo_cf, ippo_cf x MF1, MF4 (seed 10), each trained as a 0.3 cell (340 updates), with
#    checks at updates 44, 170, 340 -> results\replay_check_<Tag>\REPLAY_CHECK.md               ~1.5-2 h
# It uses 4 cores; it can run next to the 0.5 run (12 workers), but then both are a little slower.
#   .\Run-ReplayCheck.ps1
#   .\Run-ReplayCheck.ps1 -Python python      another python
# The models\*.pt files stay on this computer (git ignores *.pt); commit the rest (the last line printed).
[CmdletBinding()]
param([string]$Tag = "pc2", [string]$Python = "")
$ErrorActionPreference = "Stop"
$Here = $PSScriptRoot
$Root = Split-Path -Parent $Here
$Py = Join-Path $Root "thesis_env\Scripts\python.exe"
if (-not (Test-Path $Py)) { $Py = "python" }
if ($Python) { $Py = $Python }
if ($Tag -notmatch '^[A-Za-z0-9_-]+$') { throw "Tag: letters, digits, - and _ only" }
Set-Location $Here
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONIOENCODING = "utf-8"
if (-not (Select-String -Path "v3_replay_check.py" -Pattern '^VERSION = "EEMARL v3 replay check 0\.1 ' -Quiet)) {
    throw "v3_replay_check.py is not 0.1 (git pull first?)"
}
foreach ($f in @("MF1", "MF4")) {
    if (-not (Test-Path "results\stage3b_$Tag\cells\bc_team_a\$f\s10\actor.pt")) {
        throw "results\stage3b_$Tag\cells\bc_team_a\$f\s10\actor.pt is missing (the 0.3 run's starts on this computer)"
    }
    if (-not (Test-Path "results\stage4_v03_$Tag\cells\mappo_cf\w0.125\$f\s10\result.json")) {
        throw "results\stage4_v03_$Tag is missing: git pull first"
    }
}
Add-Type -Namespace V3RC -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);'
[void][V3RC.Power]::SetThreadExecutionState([uint32]"0x80000001")    # no sleep
$t0 = Get-Date
try {
    Write-Host "EEMARL v3 replay check (tag $Tag), python $Py"
    & $Py v3_replay_check.py --selftest --tag $Tag
    if ($LASTEXITCODE -ne 0) { throw "replay selftest failed" }
    & $Py v3_replay_check.py --workers 4 --tag $Tag
    if ($LASTEXITCODE -ne 0) { throw "replay check failed" }
    Write-Host ("REPLAY CHECK DONE in {0:N1} min: results\replay_check_$Tag\REPLAY_CHECK.md" -f ((Get-Date) - $t0).TotalMinutes)
    Write-Host "Commit: git add `"EEMARL v3/results/replay_check_$Tag`""
}
finally {
    [void][V3RC.Power]::SetThreadExecutionState([uint32]"0x80000000")
}
