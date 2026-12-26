# EEMARL v3 audit (development data only; no evaluation run is read). CPU only; any computer.
#   1. selftest (test_v3.py, incl. the audit-4 leakage checks) -> results\SELFTEST.json          ~2 min
#   2. audit rules (146) on the three Stage 2 worlds (v3_headroom.py --stage audit)              ~1 h with 6 workers
#   3. full result verification: every saved run checked, every job run again (v3_verify.py)    ~2-2.5 h with 6 workers
#   4. audit report (v3_audit.py) -> results\audit\AUDIT.md, quoting the selftest and the verifier
# The computer is kept awake while the script runs (Windows sleep stops the workers; it cost 4 h on the dev PC).
# The encoder v3 weights (results\encoder\*\*\weights.npz, committed) must be present.
#   .\Run-Audit.ps1                 workers = logical processors - 2, at most 20 (each worker needs ~0.4 GB)
#   .\Run-Audit.ps1 -Workers 6
# Afterwards commit results\audit, results\VERIFY.*, results\SELFTEST.json (the last line of the output).
param([int]$Workers = 0)
$ErrorActionPreference = "Stop"
$Here = $PSScriptRoot
$Root = Split-Path -Parent $Here
$Py = Join-Path $Root "thesis_env\Scripts\python.exe"
if (-not (Test-Path $Py)) { $Py = "python" }
if ($Workers -le 0) { $Workers = [Math]::Max(1, [Math]::Min(20, [Environment]::ProcessorCount - 2)) }
Set-Location $Here
$env:PYTHONDONTWRITEBYTECODE = "1"

Add-Type -Namespace V3 -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);'
[void][V3.Power]::SetThreadExecutionState([uint32]"0x80000001")      # ES_CONTINUOUS | ES_SYSTEM_REQUIRED: no sleep
$t0 = Get-Date
try {
    Write-Host "EEMARL v3 audit: $Workers workers, python $Py"
    & $Py test_v3.py
    if ($LASTEXITCODE -ne 0) { throw "EEMARL v3 selftest failed" }

    & $Py v3_headroom.py --dataset camlds --stage audit --workers $Workers
    if ($LASTEXITCODE -ne 0) { throw "audit camlds failed" }
    foreach ($g in @("privesc", "none")) {
        & $Py v3_headroom.py --dataset casinolimit --goal $g --stage audit --workers $Workers
        if ($LASTEXITCODE -ne 0) { throw "audit casinolimit $g failed" }
    }

    & $Py v3_verify.py --workers $Workers
    $verified = $LASTEXITCODE
    & $Py v3_audit.py
    if ($LASTEXITCODE -ne 0) { throw "audit report failed" }
    if ($verified -ne 0) { throw "result verification FAILED: see results\VERIFY.md (the audit report was written)" }
    Write-Host ("AUDIT DONE in {0:N1} h: results\audit\AUDIT.md, results\VERIFY.md" -f ((Get-Date) - $t0).TotalHours)
    Write-Host 'Commit: git add "EEMARL v3/results/audit" "EEMARL v3/results/VERIFY.json" "EEMARL v3/results/VERIFY.md" "EEMARL v3/results/SELFTEST.json"'
}
finally {
    [void][V3.Power]::SetThreadExecutionState([uint32]"0x80000000")  # ES_CONTINUOUS: normal sleep again
}
