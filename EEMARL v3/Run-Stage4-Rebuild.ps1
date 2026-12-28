# HISTORY (Stage 4 0.1 / 0.2 on PC 2): v3_stage4.py is now 0.4; v3_stage4_rebuild.py refuses it. Use Run-Stage4-v04.ps1.
# EEMARL v3 Stage 4 on a computer without PC 1's Stage 3 actors (written for PC 2, 2026-12-27; development data only).
# Retrains the Stage 3 start (bc_team_joint, seeds 10-14, unchanged Stage 3 code) on this computer (kept if it is
# already there), checks it against the committed Stage 3 results, then runs all 3 arms (mappo_cf, ippo, ippo_cf) x the
# pilot's scales x MF1, MF4 x seeds 10-14 from it (unchanged Stage 4 code; v3_stage4_rebuild.py). Writes only
# results\stage3_<StartTag> and results\stage4_<Tag>; results\stage3 and results\stage4 (PC 1) are not touched.
# CPU only (one thread per worker).
#   Stage 4 0.1 (done): .\Run-Stage4-Rebuild.ps1                      tag pc2, 60 cells
#   Stage 4 0.2:        .\Run-Stage4-Rebuild.ps1 -Tag pc2_v02 -StartTag pc2   the same starts, 30 cells
#   (unknown parameters stop the script; with -StartTag, missing starts stop it instead of being retrained)
#   1. Stage 3 and Stage 4 selftests (their records go to results\stage4_<Tag>\selftest; the committed
#      results\SELFTEST_STAGE3.json and SELFTEST_STAGE4.json are put back)                         ~1 min
#   2. Stage 4 smoke and the rebuild smoke (temporary folders)                                       ~1 min
#   3. the 10 starts (Stage 3 cells; 0 to run if results\stage3_<StartTag> already holds them)        ~5 min
#   4. the cells, seed first (every arm of a seed before the next seed)                              ~20-30 min per cell
#   5. START_CHECK.json + report -> results\stage4_<Tag>\STAGE4.md, STAGE4.json
# The computer is kept awake while the script runs. Finished cells are kept: if it stops, run it again.
#   .\Run-Stage4-Rebuild.ps1               workers = min(20, logical processors - 2, free memory / 1.5 GB), tag pc2
#   .\Run-Stage4-Rebuild.ps1 -Workers 12
#   .\Run-Stage4-Rebuild.ps1 -Python python      another python (default: ..\thesis_env if present, else python)
# The actor.pt files stay on this computer (git ignores *.pt). Commit the rest (last line).
[CmdletBinding()]
param([int]$Workers = 0, [string]$Tag = "pc2", [string]$StartTag = "", [string]$Python = "")
$ErrorActionPreference = "Stop"
$Here = $PSScriptRoot
$Root = Split-Path -Parent $Here
$Py = Join-Path $Root "thesis_env\Scripts\python.exe"
if (-not (Test-Path $Py)) { $Py = "python" }
if ($Python) { $Py = $Python }
if ($Workers -le 0) {
    $freeGB = (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB
    $Workers = [Math]::Max(1, [Math]::Min([Math]::Min(20, [Environment]::ProcessorCount - 2), [Math]::Floor($freeGB / 1.5)))
}
if (-not $StartTag) { $StartTag = $Tag }
if ($Tag -notmatch '^[A-Za-z0-9_-]+$' -or $StartTag -notmatch '^[A-Za-z0-9_-]+$') { throw "Tag, StartTag: letters, digits, - and _ only" }
Set-Location $Here
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONIOENCODING = "utf-8"

$Selftests = @("SELFTEST_STAGE3.json", "SELFTEST_STAGE4.json")
$Keep = Join-Path $Here "results\stage4_$Tag\selftest"
$Backup = Join-Path ([System.IO.Path]::GetTempPath()) ("v3_stage4_rebuild_" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force -Path $Backup | Out-Null
New-Item -ItemType Directory -Force -Path $Keep | Out-Null
foreach ($n in $Selftests) { if (Test-Path "results\$n") { Copy-Item "results\$n" (Join-Path $Backup $n) -Force } }

function Restore-Selftest([string]$Name) {
    $b = Join-Path $Backup $Name
    if (Test-Path $b) { Copy-Item $b "results\$Name" -Force }
}

function Invoke-Selftest([string]$Script, [string]$Name) {
    & $Py $Script
    $code = $LASTEXITCODE
    if (Test-Path "results\$Name") { Copy-Item "results\$Name" (Join-Path $Keep $Name) -Force }
    Restore-Selftest $Name
    if ($code -ne 0) { throw "$Script failed (record: results\stage4_$Tag\selftest\$Name)" }
}

Add-Type -Namespace V3S4R -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);'
[void][V3S4R.Power]::SetThreadExecutionState([uint32]"0x80000001")    # ES_CONTINUOUS | ES_SYSTEM_REQUIRED: no sleep
$t0 = Get-Date
try {
    Write-Host "EEMARL v3 Stage 4 (rebuilt start, tag $Tag, starts $StartTag): $Workers workers, python $Py"
    & $Py -c "import sys, numpy, scipy, torch; print('python', sys.version.split()[0], 'numpy', numpy.__version__, 'scipy', scipy.__version__, 'torch', torch.__version__)"
    if ($LASTEXITCODE -ne 0) { throw "python, numpy, scipy and torch are needed" }
    Invoke-Selftest "test_stage3.py" "SELFTEST_STAGE3.json"
    Invoke-Selftest "test_stage4.py" "SELFTEST_STAGE4.json"
    & $Py v3_stage4.py --smoke
    if ($LASTEXITCODE -ne 0) { throw "Stage 4 smoke failed" }
    & $Py v3_stage4_rebuild.py --smoke
    if ($LASTEXITCODE -ne 0) { throw "rebuild smoke failed" }
    if ($StartTag -ne $Tag) { & $Py v3_stage4_rebuild.py --workers $Workers --tag $Tag --start-tag $StartTag }
    else { & $Py v3_stage4_rebuild.py --workers $Workers --tag $Tag }
    if ($LASTEXITCODE -ne 0) { throw "Stage 4 run failed" }
    Write-Host ("STAGE 4 (rebuilt start) DONE in {0:N1} min: results\stage4_$Tag\STAGE4.md" -f ((Get-Date) - $t0).TotalMinutes)
    Write-Host "Commit: git add `"EEMARL v3/results/stage3_$StartTag`" `"EEMARL v3/results/stage4_$Tag`""
}
finally {
    foreach ($n in $Selftests) { Restore-Selftest $n }
    Remove-Item -Recurse -Force $Backup -ErrorAction SilentlyContinue
    [void][V3S4R.Power]::SetThreadExecutionState([uint32]"0x80000000")  # ES_CONTINUOUS: normal sleep again
}
