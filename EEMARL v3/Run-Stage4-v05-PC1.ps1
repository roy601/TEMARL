# EEMARL v3 Stage 4 0.5, PC 1 variant (written 2026-12-30; development data only). Same code and values as
# Run-Stage4-v05.ps1 (PC 2's runner); the only difference is where the starts come from.
# Why a variant: PC 2's Stage 3b starts are not on PC 1 (git keeps no actor.pt), and a start retrained on another
# computer has the same score but other weights (PLAN.md 5.5). So this runner trains PC 1's OWN starts and runs BOTH
# arms from them on PC 1: mappo_cf_priv - mappo_cf is then paired by cell on one computer and one start (it changes
# only the critic's inputs). The stop rule (mappo_cf_priv - comparator (a), E1 +0.5) is unchanged. Do NOT run
# Run-Stage4-v05.ps1 -Tag pc2 on PC 1: it would retrain PC 2's starts and overwrite PC 2's start records.
# 1. Stage 3, 3b and 4 selftests (records -> results\stage4_v05_<Tag>\selftest; the committed SELFTEST_*.json are
#    put back)                                                                                       ~1 min
# 2. Stage 3b and Stage 4 smokes (temporary folders)                                                ~1 min
# 3. Stage 3b: the 10 BC starts (seeds 10-14 x MF1, MF4) -> results\stage3b_<Tag>; the script stops here if the
#    Stage 3b gate fails                                                                  ~5 min with 10 workers
# 4. Stage 4 0.5: mappo_cf_priv and mappo_cf x MF1, MF4 x seeds 10-14 = 20 cells, all at once
#    -> results\stage4_v05_<Tag>\STAGE4.md (mappo_cf_priv - mappo_cf, both - comparator (a), the stop rule line)
#                                                                                         ~1-1.5 h with 20 workers
# 5. extra numbers (selection curves) -> results\stage4_v05_<Tag>\EXTRA.md                          ~1 min
# One cell = one process on one core (torch uses 1 thread per process), so 20 cells use at most 20 cores: on PC 1
# (i7-14700K: 20 cores, 28 threads) 20 workers run every cell at the same time, and more workers would idle.
# Nothing else in results\ is written. The computer is kept awake. Finished cells are kept: if it stops, run it again.
#   .\Run-Stage4-v05-PC1.ps1                    (workers: min(20, threads - 2, free GB / 1.5))
#   .\Run-Stage4-v05-PC1.ps1 -Workers 20 -Python python
# Unknown parameters stop the script. The actor.pt files stay on this computer (git ignores *.pt); commit the rest
# (the last line printed).
[CmdletBinding()]
param([int]$Workers = 0, [string]$Tag = "pc1", [string]$Python = "")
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
$Workers = [Math]::Min($Workers, 20)                  # 20 cells: more workers would idle
if ($Tag -notmatch '^[A-Za-z0-9_-]+$') { throw "Tag: letters, digits, - and _ only" }
if ($Tag -eq "pc2") { throw "pc2 is PC 2's tag: its start records would be overwritten. Use the default (pc1)." }
Set-Location $Here
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONIOENCODING = "utf-8"
if (-not (Select-String -Path "v3_stage4.py" -Pattern '^VERSION = "EEMARL v3 stage 4 0\.5 ' -Quiet)) {
    throw "v3_stage4.py is not Stage 4 0.5: run the runner of its version (git pull first?)"
}
if (-not (Test-Path "results\standing_zones\jobs\MF4_s14.json")) { throw "results\standing_zones is missing: git pull first" }
$Out = "results\stage4_v05_$Tag"
$Starts = "results\stage3b_$Tag"

$Selftests = @("SELFTEST_STAGE3.json", "SELFTEST_STAGE3B.json", "SELFTEST_STAGE4.json")
$Keep = Join-Path $Here "$Out\selftest"
$Backup = Join-Path ([System.IO.Path]::GetTempPath()) ("v3_stage4_v05_pc1_" + [guid]::NewGuid().ToString("N"))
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

Add-Type -Namespace V3S4V05PC1 -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);'
[void][V3S4V05PC1.Power]::SetThreadExecutionState([uint32]"0x80000001")    # ES_CONTINUOUS | ES_SYSTEM_REQUIRED: no sleep
$t0 = Get-Date
try {
    Write-Host ("EEMARL v3 Stage 4 0.5, PC 1 variant (tag $Tag): $Workers workers on {0} threads, python $Py" -f [Environment]::ProcessorCount)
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
    & $Py v3_stage4.py --workers $Workers --arms mappo_cf_priv mappo_cf --out $Out --start-root "$Starts\cells\bc_team_a"
    if ($LASTEXITCODE -ne 0) { throw "Stage 4 0.5 run failed" }
    & $Py v3_stage4_extra.py --root "stage4_v05_$Tag"
    if ($LASTEXITCODE -ne 0) { throw "extra numbers failed (the run itself is complete: $Out\STAGE4.md)" }
    Write-Host ("STAGE 4 0.5 (PC 1) DONE in {0:N1} min: $Out\STAGE4.md (the stop rule line), EXTRA.md" -f ((Get-Date) - $t0).TotalMinutes)
    Write-Host "Commit: git add `"EEMARL v3/results/stage3b_$Tag`" `"EEMARL v3/results/stage4_v05_$Tag`""
}
finally {
    foreach ($n in $Selftests) { Restore-Selftest $n }
    Remove-Item -Recurse -Force $Backup -ErrorAction SilentlyContinue
    [void][V3S4V05PC1.Power]::SetThreadExecutionState([uint32]"0x80000000")  # ES_CONTINUOUS: normal sleep again
}
