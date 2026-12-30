# EEMARL v3 confirmation 0.2 (CRITERIA_v3.md revision 1, frozen 2026-12-30): one dataset per computer, any computer.
# Training part (default): it trains and selects only; no evaluation run is read (v3_confirm refuses evaluation
# bundles before the opening).
#  0. checks: CRITERIA_v3.md frozen and unchanged, every encoder the listed one (stops at once if not)
#  1. Stage 3b, Stage 4 and confirmation selftests (records -> results\confirm_<Dataset>_<Tag>\selftest; the committed
#     SELFTEST_*.json are put back)                                                                   ~2 min
#  2. the confirmation smoke (tiny start and cells, a dry opening on SELECT bundles; temporary folder) ~1 min
#  3. CasinoLimit only: the development start check (10 BC starts of CL1, CL4, seeds 10-14, select runs; their gate
#     and the teacher = the zone-standing addendum's rule exactly) -> results\stage3b_casinolimit_dev_<Tag>. If it
#     fails, the script stops before any confirmation start (CRITERIA_v3 section 8).
#  4. the 50 BC starts (5 folds x seeds 20-29) -> results\confirm_<Dataset>_<Tag>\starts; stops if their gate fails
#  5. the 100 learned cells (mappo_cf and ippo x 5 folds x seeds 20-29) -> results\confirm_<Dataset>_<Tag>\cells
# Opening (-Open, ONLY on the study owner's separate instruction, once, on the computer that did the training: the
# actors stay there): comparator (a), the start and both arms on the evaluation runs -> CONFIRMATION.md.
# Workers: one process per cell (torch uses 1 thread per process), as many as the threads allow (threads - 2) and
# the free memory allows (GB per worker: CasinoLimit starts 3.5, everything else 1.5, opening 2.5).
# The computer is kept awake. Finished work is kept: if it stops, run the same command again.
#   .\Run-Confirm.ps1 -Dataset camlds                      (training; tag "final")
#   .\Run-Confirm.ps1 -Dataset casinolimit
#   .\Run-Confirm.ps1 -Dataset camlds -Open                (the opening, by instruction only)
# Python: -Python, else the active virtual environment, else <repo>\thesis_env, else <repo>\.venv, else python.
# The actor.pt files stay on this computer (git ignores *.pt); commit the rest (the lines printed at the end).
[CmdletBinding()]
param([Parameter(Mandatory = $true)][ValidateSet("camlds", "casinolimit")][string]$Dataset,
      [string]$Tag = "final", [int]$Workers = 0, [int]$StartWorkers = 0, [string]$Python = "", [switch]$Open)
$ErrorActionPreference = "Stop"
$Here = $PSScriptRoot
$Root = Split-Path -Parent $Here
function Test-Python([string]$Candidate) {
    # $true if this python runs and has numpy, scipy and torch (a broken environment is skipped, not used)
    $ErrorActionPreference = "Continue"
    try { & $Candidate -c "import numpy, scipy, torch" *> $null; return ($LASTEXITCODE -eq 0) } catch { return $false }
}
$Candidates = if ($Python) { @($Python) } else {
    @($(if ($env:VIRTUAL_ENV) { Join-Path $env:VIRTUAL_ENV "Scripts\python.exe" }),
      (Join-Path $Root "thesis_env\Scripts\python.exe"), (Join-Path $Root ".venv\Scripts\python.exe")) |
        Where-Object { $_ -and (Test-Path $_) }
}
$Candidates = @($Candidates) + $(if (-not $Python) { @("python") } else { @() })
$Py = $null
foreach ($c in $Candidates) { if (Test-Python $c) { $Py = $c; break } }
if (-not $Py) { throw "no python with numpy, scipy and torch found (tried: $($Candidates -join ', ')); activate the right environment or give -Python" }
if ($Tag -notmatch '^[A-Za-z0-9_-]+$') { throw "Tag: letters, digits, - and _ only" }
$Threads = [Environment]::ProcessorCount
$FreeGB = (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB
function Get-Workers([double]$PerGB, [int]$Jobs) {
    return [int][Math]::Max(1, [Math]::Min([Math]::Min($Threads - 2, $Jobs), [Math]::Floor($FreeGB / $PerGB)))
}
$StartGB = if ($Dataset -eq "casinolimit") { 3.5 } else { 1.5 }   # CasinoLimit BC starts peaked at 3.3 GB (dev PC)
$CellW = if ($Workers -gt 0) { [Math]::Min($Workers, 100) } else { Get-Workers 1.5 100 }   # a CasinoLimit cell: 0.84 GB
$StartW = if ($StartWorkers -gt 0) { [Math]::Min($StartWorkers, 50) } else { [Math]::Min((Get-Workers $StartGB 50), $CellW) }
$DevW = [Math]::Min($StartW, 10)
$OpenW = if ($Workers -gt 0) { [Math]::Min($Workers, 50) } else { Get-Workers 2.5 50 }
if ($CellW * 1.5 -gt $FreeGB) {
    Write-Warning ("{0} workers may need about {1:N0} GB; {2:N1} GB is free. Fewer workers (or closing other programs) avoids an out-of-memory stop." -f $CellW, ($CellW * 1.5), $FreeGB)
}
Set-Location $Here
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONIOENCODING = "utf-8"
if (-not (Select-String -Path "v3_confirm.py" -Pattern '^VERSION = "EEMARL v3 confirmation 0\.2 ' -Quiet)) {
    throw "v3_confirm.py is not confirmation 0.2: run the runner of its version (git pull first?)"
}
if (-not (Select-String -Path "v3_stage4.py" -Pattern '^VERSION = "EEMARL v3 stage 4 0\.5 ' -Quiet)) {
    throw "v3_stage4.py is not Stage 4 0.5 (the confirmation was written on 0.5's code)"
}
$Folds = if ($Dataset -eq "camlds") { @("MF1", "MF2", "MF3", "MF4", "MF5") } else { @("CL1", "CL2", "CL3", "CL4", "CL5") }
foreach ($f in $Folds) {
    if (-not (Test-Path "results\encoder\$Dataset\$f\weights.npz")) { throw "results\encoder\$Dataset\$f\weights.npz is missing: git pull first" }
}
if ($Dataset -eq "casinolimit" -and -not (Test-Path "results\standing_zones_cl\STANDING_ZONES_CL.json")) {
    throw "results\standing_zones_cl (CasinoLimit's comparator (a)) is missing: git pull first"
}
$Out = "results\confirm_${Dataset}_$Tag"
$Dev = "results\stage3b_${Dataset}_dev_$Tag"

$Selftests = @("SELFTEST_STAGE3B.json", "SELFTEST_STAGE4.json", "SELFTEST_CONFIRM.json")
$Keep = Join-Path $Here "$Out\selftest"
$Backup = Join-Path ([System.IO.Path]::GetTempPath()) ("v3_confirm_" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force -Path $Backup | Out-Null
foreach ($n in $Selftests) { if (Test-Path "results\$n") { Copy-Item "results\$n" (Join-Path $Backup $n) -Force } }

function Restore-Selftest([string]$Name) {
    $b = Join-Path $Backup $Name
    if (Test-Path $b) { Copy-Item $b "results\$Name" -Force }
}

function Invoke-Selftest([string]$Script, [string]$Name) {
    New-Item -ItemType Directory -Force -Path $Keep | Out-Null
    & $Py $Script
    $code = $LASTEXITCODE
    if (Test-Path "results\$Name") { Copy-Item "results\$Name" (Join-Path $Keep $Name) -Force }
    Restore-Selftest $Name
    if ($code -ne 0) { throw "$Script failed (record: $Out\selftest\$Name)" }
}

Add-Type -Namespace V3CF -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);'
[void][V3CF.Power]::SetThreadExecutionState([uint32]"0x80000001")    # ES_CONTINUOUS | ES_SYSTEM_REQUIRED: no sleep
$t0 = Get-Date
try {
    $mode = if ($Open) { "OPENING" } else { "training part" }
    Write-Host ("EEMARL v3 confirmation 0.2, $mode ($Dataset, tag $Tag) on {0}: {1} threads, {2:N1} GB free; python $Py" -f $env:COMPUTERNAME, $Threads, $FreeGB)
    & $Py -c "import sys, numpy, scipy, torch; print('python', sys.version.split()[0], 'numpy', numpy.__version__, 'scipy', scipy.__version__, 'torch', torch.__version__)"
    if ($LASTEXITCODE -ne 0) { throw "python, numpy, scipy and torch are needed (activate the right environment, or give -Python)" }
    & $Py v3_confirm.py --dataset $Dataset --check
    if ($LASTEXITCODE -ne 0) { throw "CRITERIA_v3.md is not frozen, differs from its frozen hash, or an encoder is not the listed one: nothing was started (git pull?)" }
    if ($Open) {
        Write-Host "THE OPENING: $OpenW workers"
        & $Py v3_confirm.py --dataset $Dataset --open --workers $OpenW --tag $Tag
        if ($LASTEXITCODE -ne 0) { throw "the opening failed or was refused (see the message above)" }
        Write-Host ("OPENING DONE in {0:N1} min: $Out\CONFIRMATION.md" -f ((Get-Date) - $t0).TotalMinutes)
        Write-Host "Commit: git add `"EEMARL v3/$($Out -replace '\\','/')`"; git commit -m `"EEMARL v3 confirmation opened: $Dataset`"; git pull --no-rebase --no-edit; git push"
        return
    }
    Write-Host "workers: starts $StartW, cells $CellW$(if ($Dataset -eq 'casinolimit') { ", development start check $DevW" })"
    Invoke-Selftest "test_stage3b.py" "SELFTEST_STAGE3B.json"
    Invoke-Selftest "test_stage4.py" "SELFTEST_STAGE4.json"
    Invoke-Selftest "test_confirm.py" "SELFTEST_CONFIRM.json"
    & $Py v3_confirm.py --dataset $Dataset --smoke
    if ($LASTEXITCODE -ne 0) { throw "confirmation smoke failed" }
    if ($Dataset -eq "casinolimit") {
        & $Py v3_confirm.py --dataset casinolimit --dev-starts --workers $DevW --tag $Tag
        if ($LASTEXITCODE -eq 2) { throw "CasinoLimit development start check FAIL: see $Dev\starts\STAGE3B.md. No confirmation start was made; tell the study owner." }
        if ($LASTEXITCODE -ne 0) { throw "the development start check failed" }
    }
    & $Py v3_confirm.py --dataset $Dataset --starts --workers $StartW --tag $Tag
    if ($LASTEXITCODE -eq 3) { throw "CRITERIA_v3.md is not frozen (or differs from its frozen hash): nothing was started" }
    if ($LASTEXITCODE -eq 2) { throw "start gate FAIL: see $Out\starts\STAGE3B.md (no cell started)" }
    if ($LASTEXITCODE -ne 0) { throw "the starts failed" }
    & $Py v3_confirm.py --dataset $Dataset --cells --workers $CellW --tag $Tag
    if ($LASTEXITCODE -eq 3) { throw "CRITERIA_v3.md is not frozen (or differs from its frozen hash)" }
    if ($LASTEXITCODE -eq 4) { throw "the cells finished with problems (see above): run the same command again; if they stay, tell the study owner" }
    if ($LASTEXITCODE -ne 0) { throw "the cells failed" }
    Write-Host ("CONFIRMATION TRAINING DONE in {0:N1} min: $Out (no evaluation run was read)" -f ((Get-Date) - $t0).TotalMinutes)
    $add = "`"EEMARL v3/$($Out -replace '\\','/')`"" + $(if ($Dataset -eq "casinolimit") { " `"EEMARL v3/$($Dev -replace '\\','/')`"" } else { "" })
    Write-Host "Commit BEFORE the opening: git add $add; git commit -m `"EEMARL v3 confirmation training: $Dataset`"; git pull --no-rebase --no-edit; git push"
    Write-Host "The opening (only on the study owner's instruction, on THIS computer): .\Run-Confirm.ps1 -Dataset $Dataset -Tag $Tag -Open"
}
finally {
    foreach ($n in $Selftests) { Restore-Selftest $n }
    Remove-Item -Recurse -Force $Backup -ErrorAction SilentlyContinue
    [void][V3CF.Power]::SetThreadExecutionState([uint32]"0x80000000")  # ES_CONTINUOUS: normal sleep again
}
