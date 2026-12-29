# EEMARL v3 Stage 4C 0.1 (written for PC 2, 2026-12-29; development data only). 4C = the central critic with
# own-zone actors: every actor sees its own zone only; four arms (mappo, ippo, mappo_cf, ippo_cf) from the same BC
# start (Stage 3's bc_local_independent); Stage 4 0.3's values (PLAN.md section 5.10). Run it AFTER the 0.5 run has
# finished (both use every core).
# 1. Stage 3, Stage 4 and Stage 4C selftests (records -> results\stage4c_<Tag>\selftest; the committed
#    SELFTEST_*.json are put back)                                                                  ~1 min
# 2. Stage 3 and Stage 4C smokes (temporary folders)                                                ~1 min
# 3. the 10 BC starts (seeds 10-14 x MF1, MF4) -> results\stage3_local_<Tag>; trained only if missing; the script
#    stops here if their gate fails (Stage 3's 2% gate + the rule's score must equal PC 1's results\stage3)  ~5 min
# 4. Stage 4C: 4 arms x MF1, MF4 x seeds 10-14 = 40 cells -> results\stage4c_<Tag>\STAGE4C.md
#    (counterfactual cells ~80 min, GAE cells ~55 min each)                                  ~3-3.5 h with 16 workers
# Nothing else in results\ is written. The computer is kept awake. Finished cells are kept: if it stops, run it again.
#   .\Run-Stage4C.ps1 -Workers 16
#   .\Run-Stage4C.ps1 -Workers 16 -Python python      another python
# Unknown parameters stop the script. The actor.pt files stay on this computer (git ignores *.pt); commit the rest
# (the last line printed).
[CmdletBinding()]
param([int]$Workers = 0, [string]$Tag = "pc2", [string]$Python = "")
$ErrorActionPreference = "Stop"
$Here = $PSScriptRoot
$Root = Split-Path -Parent $Here
$Py = Join-Path $Root "thesis_env\Scripts\python.exe"
if (-not (Test-Path $Py)) { $Py = "python" }
if ($Python) { $Py = $Python }
if ($Workers -le 0) {
    $freeGB = (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB
    $Workers = [Math]::Max(1, [Math]::Min([Math]::Min(16, [Environment]::ProcessorCount - 2), [Math]::Floor($freeGB / 1.5)))
}
$Workers = [Math]::Min($Workers, 40)                  # 40 cells: more workers would idle
if ($Tag -notmatch '^[A-Za-z0-9_-]+$') { throw "Tag: letters, digits, - and _ only" }
Set-Location $Here
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONIOENCODING = "utf-8"
if (-not (Select-String -Path "v3_stage4c.py" -Pattern '^VERSION = "EEMARL v3 stage 4C 0\.1 ' -Quiet)) {
    throw "v3_stage4c.py is not Stage 4C 0.1: run the runner of its version (git pull first?)"
}
if (-not (Select-String -Path "v3_stage4.py" -Pattern '^VERSION = "EEMARL v3 stage 4 0\.5 ' -Quiet)) {
    throw "v3_stage4.py is not Stage 4 0.5 (Stage 4C 0.1 was written on 0.5's code)"
}
$Out = "results\stage4c_$Tag"
$Starts = "results\stage3_local_$Tag"

$Selftests = @("SELFTEST_STAGE3.json", "SELFTEST_STAGE4.json", "SELFTEST_STAGE4C.json")
$Keep = Join-Path $Here "$Out\selftest"
$Backup = Join-Path ([System.IO.Path]::GetTempPath()) ("v3_stage4c_" + [guid]::NewGuid().ToString("N"))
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
    if ($code -ne 0) { throw "$Script failed (record: $Out\selftest\$Name)" }
}

if (-not (Test-Path "results\stage3\cells\bc_local_independent\MF4\s14\result.json")) {
    throw "results\stage3 (PC 1's Stage 3 cells, the start's regression) is missing: git pull first"
}
if (-not (Test-Path "results\standing_zones\jobs\MF4_s14.json")) { throw "results\standing_zones is missing: git pull first" }

Add-Type -Namespace V3S4C -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);'
[void][V3S4C.Power]::SetThreadExecutionState([uint32]"0x80000001")    # ES_CONTINUOUS | ES_SYSTEM_REQUIRED: no sleep
$t0 = Get-Date
try {
    Write-Host "EEMARL v3 Stage 4C 0.1 (tag $Tag): $Workers workers, python $Py"
    & $Py -c "import sys, numpy, scipy, torch; print('python', sys.version.split()[0], 'numpy', numpy.__version__, 'scipy', scipy.__version__, 'torch', torch.__version__)"
    if ($LASTEXITCODE -ne 0) { throw "python, numpy, scipy and torch are needed" }
    $have = @(Get-ChildItem -Path "$Starts\cells\bc_local_independent" -Recurse -Filter "actor.pt" -ErrorAction SilentlyContinue).Count
    Write-Host "Own-zone starts already on this computer: $have of 10 (missing ones are trained in step 3)"
    Invoke-Selftest "test_stage3.py" "SELFTEST_STAGE3.json"
    Invoke-Selftest "test_stage4.py" "SELFTEST_STAGE4.json"
    Invoke-Selftest "test_stage4c.py" "SELFTEST_STAGE4C.json"
    & $Py v3_stage3.py --smoke --arms bc_local_independent
    if ($LASTEXITCODE -ne 0) { throw "Stage 3 smoke failed" }
    & $Py v3_stage4c.py --smoke
    if ($LASTEXITCODE -ne 0) { throw "Stage 4C smoke failed" }
    & $Py v3_stage4c.py --starts --workers ([Math]::Min($Workers, 10)) --tag $Tag
    if ($LASTEXITCODE -eq 2) { throw "start gate FAIL: see $Starts\START_GATE.json (Stage 4C not started)" }
    if ($LASTEXITCODE -ne 0) { throw "the starts failed" }
    & $Py v3_stage4c.py --workers $Workers --tag $Tag
    if ($LASTEXITCODE -ne 0) { throw "Stage 4C run failed" }
    Write-Host ("STAGE 4C DONE in {0:N1} min: $Out\STAGE4C.md" -f ((Get-Date) - $t0).TotalMinutes)
    Write-Host "Commit: git add `"EEMARL v3/results/stage3_local_$Tag`" `"EEMARL v3/results/stage4c_$Tag`""
}
finally {
    foreach ($n in $Selftests) { Restore-Selftest $n }
    Remove-Item -Recurse -Force $Backup -ErrorAction SilentlyContinue
    [void][V3S4C.Power]::SetThreadExecutionState([uint32]"0x80000000")  # ES_CONTINUOUS: normal sleep again
}
