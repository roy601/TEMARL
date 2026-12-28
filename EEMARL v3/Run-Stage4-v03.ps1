# HISTORY (Stage 4 0.3, run on PC 2 2026-12-28 -> results\stage4_v03_pc2): v3_stage4.py is now 0.4; run it with
# Run-Stage4-v04.ps1. This script stops unless v3_stage4.py is 0.3 (it would retrain 0.3's folder with other code).
# EEMARL v3 Stage 4 0.3 (written for PC 2, 2026-12-28; development data only).
# 1. Stage 3, 3b and 4 selftests (records -> results\stage4_v03_<Tag>\selftest; the committed SELFTEST_*.json are
#    put back)                                                                                       ~1 min
# 2. Stage 3b and Stage 4 smokes (temporary folders)                                                ~1 min
# 3. Stage 3b: the 10 BC starts of comparator (a) (seeds 10-14 x MF1, MF4) -> results\stage3b_<Tag>; the script
#    stops here if the Stage 3b gate (within 2% of the rule on every endpoint) fails                ~5-10 min
# 4. Stage 4 0.3: 3 arms x MF1, MF4 x seeds 10-14 = 30 cells from those starts, seed first
#    -> results\stage4_v03_<Tag> (C10 cells ~85 min, C00 cells ~55 min each)                         ~3 h with 15 workers
# Nothing else in results\ is written. The computer is kept awake. Finished cells are kept: if it stops, run it again.
#   .\Run-Stage4-v03.ps1 -Workers 15
#   .\Run-Stage4-v03.ps1 -Workers 15 -Python python      another python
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
    $Workers = [Math]::Max(1, [Math]::Min([Math]::Min(20, [Environment]::ProcessorCount - 2), [Math]::Floor($freeGB / 1.5)))
}
if ($Tag -notmatch '^[A-Za-z0-9_-]+$') { throw "Tag: letters, digits, - and _ only" }
Set-Location $Here
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONIOENCODING = "utf-8"
if (-not (Select-String -Path "v3_stage4.py" -Pattern '^VERSION = "EEMARL v3 stage 4 0\.3 ' -Quiet)) {
    throw "v3_stage4.py is not Stage 4 0.3: run the runner of its version (now Run-Stage4-v04.ps1)"
}
$Out = "results\stage4_v03_$Tag"
$Starts = "results\stage3b_$Tag"

$Selftests = @("SELFTEST_STAGE3.json", "SELFTEST_STAGE3B.json", "SELFTEST_STAGE4.json")
$Keep = Join-Path $Here "$Out\selftest"
$Backup = Join-Path ([System.IO.Path]::GetTempPath()) ("v3_stage4_v03_" + [guid]::NewGuid().ToString("N"))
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

if (-not (Test-Path "results\standing_zones\jobs\MF4_s14.json")) { throw "results\standing_zones is missing: git pull first" }

Add-Type -Namespace V3S4V03 -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);'
[void][V3S4V03.Power]::SetThreadExecutionState([uint32]"0x80000001")    # ES_CONTINUOUS | ES_SYSTEM_REQUIRED: no sleep
$t0 = Get-Date
try {
    Write-Host "EEMARL v3 Stage 4 0.3 (tag $Tag): $Workers workers, python $Py"
    & $Py -c "import sys, numpy, scipy, torch; print('python', sys.version.split()[0], 'numpy', numpy.__version__, 'scipy', scipy.__version__, 'torch', torch.__version__)"
    if ($LASTEXITCODE -ne 0) { throw "python, numpy, scipy and torch are needed" }
    Invoke-Selftest "test_stage3.py" "SELFTEST_STAGE3.json"
    Invoke-Selftest "test_stage3b.py" "SELFTEST_STAGE3B.json"
    Invoke-Selftest "test_stage4.py" "SELFTEST_STAGE4.json"
    & $Py v3_stage3b.py --smoke
    if ($LASTEXITCODE -ne 0) { throw "Stage 3b smoke failed" }
    & $Py v3_stage4.py --smoke
    if ($LASTEXITCODE -ne 0) { throw "Stage 4 smoke failed" }
    & $Py v3_stage3b.py --workers ([Math]::Min($Workers, 10)) --tag $Tag
    if ($LASTEXITCODE -eq 2) { throw "Stage 3b gate FAIL: see $Starts\STAGE3B.md (Stage 4 not started)" }
    if ($LASTEXITCODE -ne 0) { throw "Stage 3b failed" }
    & $Py v3_stage4.py --workers $Workers --out $Out --start-root "$Starts\cells\bc_team_a"
    if ($LASTEXITCODE -ne 0) { throw "Stage 4 0.3 run failed" }
    Write-Host ("STAGE 4 0.3 DONE in {0:N1} min: $Out\STAGE4.md" -f ((Get-Date) - $t0).TotalMinutes)
    Write-Host "Commit: git add `"EEMARL v3/results/stage3b_$Tag`" `"EEMARL v3/results/stage4_v03_$Tag`""
}
finally {
    foreach ($n in $Selftests) { Restore-Selftest $n }
    Remove-Item -Recurse -Force $Backup -ErrorAction SilentlyContinue
    [void][V3S4V03.Power]::SetThreadExecutionState([uint32]"0x80000000")  # ES_CONTINUOUS: normal sleep again
}
