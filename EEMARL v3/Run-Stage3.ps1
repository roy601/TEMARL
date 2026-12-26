# EEMARL v3 Stage 3: behaviour cloning of the decision rule (CAM-LDS, development data only; no evaluation run is read).
# CPU only (one thread per worker); any computer, planned for PC 1 because Stage 4 starts from these policies there.
#   1. Stage 3 selftest (test_stage3.py: sufficiency, leakage, memory, scoring path, determinism)   ~10 s
#   2. Stage 3 smoke (tiny cells in a temporary folder)                                              ~15 s
#   3. 3 arms x 2 development folds (MF1, MF4) x 10 seeds = 60 cells (v3_stage3.py)                 ~2.5 min per cell
#   4. gate report -> results\stage3\STAGE3.md, STAGE3.json
# The computer is kept awake while the script runs. Finished cells are kept: if it stops, run it again.
# The encoder v3 weights (results\encoder\camlds\*\weights.npz, committed) must be present.
#   .\Run-Stage3.ps1                workers = logical processors - 2, at most 20
#   .\Run-Stage3.ps1 -Workers 6
# The actor.pt files stay on this computer (git ignores *.pt): Stage 4 starts from them. Commit the rest (last line).
param([int]$Workers = 0)
$ErrorActionPreference = "Stop"
$Here = $PSScriptRoot
$Root = Split-Path -Parent $Here
$Py = Join-Path $Root "thesis_env\Scripts\python.exe"
if (-not (Test-Path $Py)) { $Py = "python" }
if ($Workers -le 0) { $Workers = [Math]::Max(1, [Math]::Min(20, [Environment]::ProcessorCount - 2)) }
Set-Location $Here
$env:PYTHONDONTWRITEBYTECODE = "1"

Add-Type -Namespace V3S3 -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);'
[void][V3S3.Power]::SetThreadExecutionState([uint32]"0x80000001")    # ES_CONTINUOUS | ES_SYSTEM_REQUIRED: no sleep
$t0 = Get-Date
try {
    Write-Host "EEMARL v3 Stage 3: $Workers workers, python $Py"
    & $Py test_stage3.py
    if ($LASTEXITCODE -ne 0) { throw "Stage 3 selftest failed" }
    & $Py v3_stage3.py --smoke
    if ($LASTEXITCODE -ne 0) { throw "Stage 3 smoke failed" }
    & $Py v3_stage3.py --workers $Workers
    if ($LASTEXITCODE -ne 0) { throw "Stage 3 run failed" }
    Write-Host ("STAGE 3 DONE in {0:N1} min: results\stage3\STAGE3.md" -f ((Get-Date) - $t0).TotalMinutes)
    Write-Host 'Commit: git add "EEMARL v3/results/stage3" "EEMARL v3/results/SELFTEST_STAGE3.json"'
}
finally {
    [void][V3S3.Power]::SetThreadExecutionState([uint32]"0x80000000")  # ES_CONTINUOUS: normal sleep again
}
