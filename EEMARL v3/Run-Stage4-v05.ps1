# EEMARL v3 Stage 4 0.5 (written for PC 2, 2026-12-29; development data only). 0.5 = one new arm, mappo_cf_priv:
# 0.3's mappo_cf whose central critic also reads the privileged block (the attacks' next command, its zone, the target,
# the commands left; training only). Budget, KL anchor, starts (results\stage3b_<Tag>, 0 to train if they are there),
# configuration C10, c*, selection, folds, seeds and bundles are 0.3's (PLAN.md section 5.9).
# 1. Stage 3, 3b and 4 selftests (records -> results\stage4_v05_<Tag>\selftest; the committed SELFTEST_*.json are
#    put back)                                                                                       ~1 min
# 2. Stage 3b and Stage 4 smokes (temporary folders)                                                ~1 min
# 3. Stage 3b: the 10 BC starts (seeds 10-14 x MF1, MF4) in results\stage3b_<Tag>; trained only if missing; the
#    script stops here if the Stage 3b gate fails
# 4. Stage 4 0.5: mappo_cf_priv x MF1, MF4 x seeds 10-14 = 10 cells + 2 reproduction cells (mappo_cf MF1 s10,
#    MF4 s10 with this code: must equal 0.3's cells exactly) -> results\stage4_v05_<Tag>     ~1.5-2 h with 12 workers
# 5. extra numbers -> results\stage4_v05_<Tag>\EXTRA.md: mappo_cf_priv - 0.3's mappo_cf (same starts), the
#    reproduction check, selection curves                                                           ~1 min
# Stop rule (PLAN 5.9): STAGE4.md says whether mappo_cf_priv - comparator (a) reaches E1 +0.5.
# Nothing else in results\ is written. The computer is kept awake. Finished cells are kept: if it stops, run it again.
#   .\Run-Stage4-v05.ps1 -Workers 12
#   .\Run-Stage4-v05.ps1 -Workers 12 -Python python      another python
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
    $Workers = [Math]::Max(1, [Math]::Min([Math]::Min(12, [Environment]::ProcessorCount - 2), [Math]::Floor($freeGB / 1.5)))
}
$Workers = [Math]::Min($Workers, 12)                  # 12 cells: more workers would idle
if ($Tag -notmatch '^[A-Za-z0-9_-]+$') { throw "Tag: letters, digits, - and _ only" }
Set-Location $Here
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONIOENCODING = "utf-8"
if (-not (Select-String -Path "v3_stage4.py" -Pattern '^VERSION = "EEMARL v3 stage 4 0\.5 ' -Quiet)) {
    throw "v3_stage4.py is not Stage 4 0.5: run the runner of its version (git pull first?)"
}
$Out = "results\stage4_v05_$Tag"
$Starts = "results\stage3b_$Tag"
$Previous = "stage4_v03_$Tag"

$Selftests = @("SELFTEST_STAGE3.json", "SELFTEST_STAGE3B.json", "SELFTEST_STAGE4.json")
$Keep = Join-Path $Here "$Out\selftest"
$Backup = Join-Path ([System.IO.Path]::GetTempPath()) ("v3_stage4_v05_" + [guid]::NewGuid().ToString("N"))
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
if (-not (Test-Path "results\$Previous\cells\mappo_cf\w0.125\MF4\s14\result.json")) {
    throw "results\$Previous (0.3's cells) is missing: git pull first, or give the -Tag of the 0.3 run"
}

Add-Type -Namespace V3S4V05 -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);'
[void][V3S4V05.Power]::SetThreadExecutionState([uint32]"0x80000001")    # ES_CONTINUOUS | ES_SYSTEM_REQUIRED: no sleep
$t0 = Get-Date
try {
    Write-Host "EEMARL v3 Stage 4 0.5 (tag $Tag): $Workers workers, python $Py"
    & $Py -c "import sys, numpy, scipy, torch; print('python', sys.version.split()[0], 'numpy', numpy.__version__, 'scipy', scipy.__version__, 'torch', torch.__version__)"
    if ($LASTEXITCODE -ne 0) { throw "python, numpy, scipy and torch are needed" }
    $have = @(Get-ChildItem -Path "$Starts\cells\bc_team_a" -Recurse -Filter "actor.pt" -ErrorAction SilentlyContinue).Count
    Write-Host "Stage 3b starts already on this computer: $have of 10 (missing ones are trained in step 3)"
    Invoke-Selftest "test_stage3.py" "SELFTEST_STAGE3.json"
    Invoke-Selftest "test_stage3b.py" "SELFTEST_STAGE3B.json"
    Invoke-Selftest "test_stage4.py" "SELFTEST_STAGE4.json"
    & $Py v3_stage3b.py --smoke
    if ($LASTEXITCODE -ne 0) { throw "Stage 3b smoke failed" }
    & $Py v3_stage4.py --smoke --arms mappo_cf mappo_cf_priv
    if ($LASTEXITCODE -ne 0) { throw "Stage 4 smoke failed" }
    & $Py v3_stage3b.py --workers ([Math]::Min($Workers, 10)) --tag $Tag
    if ($LASTEXITCODE -eq 2) { throw "Stage 3b gate FAIL: see $Starts\STAGE3B.md (Stage 4 not started)" }
    if ($LASTEXITCODE -ne 0) { throw "Stage 3b failed" }
    & $Py v3_stage4.py --workers $Workers --repro --out $Out --start-root "$Starts\cells\bc_team_a"
    if ($LASTEXITCODE -ne 0) { throw "Stage 4 0.5 run failed" }
    & $Py v3_stage4_extra.py --root "stage4_v05_$Tag" --previous $Previous --pair mappo_cf_priv=mappo_cf
    if ($LASTEXITCODE -ne 0) { throw "extra numbers failed (the run itself is complete: $Out\STAGE4.md)" }
    Write-Host ("STAGE 4 0.5 DONE in {0:N1} min: $Out\STAGE4.md (stop rule line), EXTRA.md (reproduction)" -f ((Get-Date) - $t0).TotalMinutes)
    Write-Host "Commit: git add `"EEMARL v3/results/stage3b_$Tag`" `"EEMARL v3/results/stage4_v05_$Tag`""
}
finally {
    foreach ($n in $Selftests) { Restore-Selftest $n }
    Remove-Item -Recurse -Force $Backup -ErrorAction SilentlyContinue
    [void][V3S4V05.Power]::SetThreadExecutionState([uint32]"0x80000000")  # ES_CONTINUOUS: normal sleep again
}
