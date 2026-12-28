# HISTORY (Stage 4 0.1 / 0.2 on PC 1): the current v3_stage4.py is 0.4, which starts from Stage 3b; run it with
# Run-Stage4-v04.ps1. This script stops unless v3_stage4.py is 0.1 or 0.2.
# EEMARL v3 Stage 4: multi-agent PPO from the behaviour-cloned joint rule (CAM-LDS, team inputs, development pilot;
# development data only: no evaluation run is read). CPU only (one thread per worker). Runs on PC 1: the warm starts
# are Stage 3's actor.pt files (results\stage3\cells\bc_team_joint\<fold>\s<seed>\actor.pt), which exist only there.
#   1. Stage 4 selftest (test_stage4.py: fork, shadow, compaction, Lagrangian, credit, critics, warm start,
#      critic warm-up, KL anchor schedule, selection, determinism)                               ~10 s
#   2. Stage 4 smoke (tiny cells from a tiny BC start, temporary folder)                             ~10 s
#   3. Stage 4 0.2: 3 arms (mappo_cf, ippo, ippo_cf) x scale 0.125 x 2 development folds (MF1, MF4) x 5 seeds = 30
#      cells (0.1: 2 scales, 60 cells, in results\stage4 and results\stage4_pc2)                     ~20-25 min per cell
#   4. report -> results\stage4_v02\STAGE4.md, STAGE4.json
# The computer is kept awake while the script runs. Finished cells are kept: if it stops, run it again.
#   .\Run-Stage4.ps1                workers = min(20, logical processors - 2, free memory / 1.5 GB)
#   .\Run-Stage4.ps1 -Workers 8
# The actor.pt files stay on this computer (git ignores *.pt). Commit the rest (last line).
param([int]$Workers = 0)
$ErrorActionPreference = "Stop"
$Here = $PSScriptRoot
$Root = Split-Path -Parent $Here
$Py = Join-Path $Root "thesis_env\Scripts\python.exe"
if (-not (Test-Path $Py)) { $Py = "python" }
if ($Workers -le 0) {
    $freeGB = (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB
    $Workers = [Math]::Max(1, [Math]::Min([Math]::Min(20, [Environment]::ProcessorCount - 2), [Math]::Floor($freeGB / 1.5)))
}
Set-Location $Here
$env:PYTHONDONTWRITEBYTECODE = "1"
if (-not (Select-String -Path "v3_stage4.py" -Pattern '^VERSION = "EEMARL v3 stage 4 0\.[12] ' -Quiet)) {
    throw "v3_stage4.py is not Stage 4 0.1 or 0.2: run the runner of its version (now Run-Stage4-v04.ps1)"
}

$starts = @(Get-ChildItem -Path "results\stage3\cells\bc_team_joint" -Recurse -Filter "actor.pt" -ErrorAction SilentlyContinue)
if ($starts.Count -ne 20) {
    throw "Stage 4 needs the 20 Stage 3 actors (results\stage3\cells\bc_team_joint\*\s*\actor.pt); found $($starts.Count)"
}

Add-Type -Namespace V3S4 -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);'
[void][V3S4.Power]::SetThreadExecutionState([uint32]"0x80000001")    # ES_CONTINUOUS | ES_SYSTEM_REQUIRED: no sleep
$t0 = Get-Date
try {
    Write-Host "EEMARL v3 Stage 4: $Workers workers, python $Py"
    & $Py test_stage4.py
    if ($LASTEXITCODE -ne 0) { throw "Stage 4 selftest failed" }
    & $Py v3_stage4.py --smoke
    if ($LASTEXITCODE -ne 0) { throw "Stage 4 smoke failed" }
    & $Py v3_stage4.py --workers $Workers
    if ($LASTEXITCODE -ne 0) { throw "Stage 4 run failed" }
    Write-Host ("STAGE 4 DONE in {0:N1} min: results\stage4_v02\STAGE4.md" -f ((Get-Date) - $t0).TotalMinutes)
    Write-Host 'Commit: git add "EEMARL v3/results/stage4_v02" "EEMARL v3/results/SELFTEST_STAGE4.json"'
}
finally {
    [void][V3S4.Power]::SetThreadExecutionState([uint32]"0x80000000")  # ES_CONTINUOUS: normal sleep again
}
