# EEMARL v3 encoder study 0.2 (EXPLORATORY, after the opening): the confirmation pipeline with another encoder.
# One dataset and one architecture per call; any computer. Uses the committed encoder weights of this study
# (results\encoder_arch\<Arch>\<Dataset>); trains the 50 BC starts and 100 cells (mappo_cf, ippo) into
# results\confirm_<Dataset>_arch_<Arch>, then opens them on the evaluation runs (default; -NoOpen stops before) and,
# when every opened encoder is there, writes results\encoder_arch\COMPARE_<Dataset>.md.
#  0. checks: CRITERIA_v3.md unchanged, this study's encoders = their records
#  1. self-tests (test_arch, test_stage3b, test_stage4, test_confirm; committed SELFTEST_*.json are put back)
#  2. smoke (tiny start and cells, dry opening on select bundles; temporary folder)
#  3. the 50 starts (gate within 2% of this encoder's comparator (a)), 4. the 100 cells, 5. the opening + compare
# CasinoLimit: the opening is refused until the GRU's CasinoLimit opening (results\confirm_casinolimit_final\open).
# -Device cuda: Stage 4's PPO update on the GPU (v3_gpu.py), results in results\confirm_<Dataset>_arch_<Arch>_gpu.
#   It first runs test_gpu.py and the GPU probe (v3_gpu.py --probe: CPU and GPU agree on one update, how many
#   processes the GPU takes); it stops if the probe fails. -Arch gru (GPU only): the confirmation's own encoder with
#   the GPU update, a reference for what the device alone changes (its BC starts are the confirmation's own, copied:
#   they are CPU-only and seeded, so a new run would train the same).
# Finished work is kept: if it stops, run the same command again.
#   .\Run-Arch.ps1 -Dataset camlds -Arch lstm
#   .\Run-Arch.ps1 -Dataset camlds -Arch lstm -Device cuda
[CmdletBinding()]
param([Parameter(Mandatory = $true)][ValidateSet("camlds", "casinolimit")][string]$Dataset,
      [Parameter(Mandatory = $true)][ValidateSet("lstm", "transformer", "gru")][string]$Arch,
      [ValidateSet("cpu", "cuda")][string]$Device = "cpu",
      [int]$Workers = 0, [string]$Python = "", [switch]$NoOpen)
$ErrorActionPreference = "Stop"
$Here = $PSScriptRoot
$Root = Split-Path -Parent $Here
if ($Arch -eq "gru" -and $Device -ne "cuda") { throw "-Arch gru is the GPU reference only (-Device cuda); its CPU run is the confirmation itself" }
$Need = if ($Device -eq "cuda") { "import numpy, scipy, torch; assert torch.cuda.is_available()" } else { "import numpy, scipy, torch" }
function Test-Python([string]$Candidate) {
    $ErrorActionPreference = "Continue"
    try { & $Candidate -c $Need *> $null; return ($LASTEXITCODE -eq 0) } catch { return $false }
}
$Candidates = if ($Python) { @($Python) } else {
    @($(if ($env:VIRTUAL_ENV) { Join-Path $env:VIRTUAL_ENV "Scripts\python.exe" }),
      (Join-Path $Root "thesis_env\Scripts\python.exe"), (Join-Path $Root ".venv\Scripts\python.exe")) |
        Where-Object { $_ -and (Test-Path $_) }
}
$Candidates = @($Candidates) + $(if (-not $Python) { @("python") } else { @() })
$Py = $null
foreach ($c in $Candidates) { if (Test-Python $c) { $Py = $c; break } }
if (-not $Py) { throw "no python with numpy, scipy and torch$(if ($Device -eq 'cuda') { ' (with CUDA)' }) found (tried: $($Candidates -join ', ')); give -Python" }
$Threads = [Environment]::ProcessorCount
$FreeGB = (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB
function Get-Workers([double]$PerGB, [int]$Jobs) {
    return [int][Math]::Max(1, [Math]::Min([Math]::Min($Threads - 2, $Jobs), [Math]::Floor($FreeGB / $PerGB)))
}
$StartGB = if ($Dataset -eq "casinolimit") { 3.5 } else { 1.5 }
# -Workers caps the worker count; the free memory caps it too (a CasinoLimit start needs about 3.5 GB)
$CellW = [Math]::Min((Get-Workers 1.5 100), $(if ($Workers -gt 0) { $Workers } else { 100 }))
$StartW = [Math]::Min((Get-Workers $StartGB 50), $CellW)
$OpenW = [Math]::Min((Get-Workers 2.5 50), $(if ($Workers -gt 0) { $Workers } else { 50 }))
Set-Location $Here
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONIOENCODING = "utf-8"
if (-not (Select-String -Path "v3_arch.py" -Pattern '^VERSION = "EEMARL v3 encoder study 0\.2 ' -Quiet)) { throw "v3_arch.py is not encoder study 0.2 (git pull?)" }
if ($Device -eq "cuda" -and -not (Select-String -Path "v3_gpu.py" -Pattern '^VERSION = "EEMARL v3 gpu update 0\.1 ' -Quiet)) { throw "v3_gpu.py is not gpu update 0.1 (git pull?)" }
if (-not (Select-String -Path "v3_confirm.py" -Pattern '^VERSION = "EEMARL v3 confirmation 0\.2 ' -Quiet)) { throw "v3_confirm.py is not confirmation 0.2" }
$Folds = if ($Dataset -eq "camlds") { @("MF1", "MF2", "MF3", "MF4", "MF5") } else { @("CL1", "CL2", "CL3", "CL4", "CL5") }
foreach ($f in $Folds) {
    if ($Arch -ne "gru" -and -not (Test-Path "results\encoder_arch\$Arch\$Dataset\$f\weights.npz")) { throw "results\encoder_arch\$Arch\$Dataset\$f\weights.npz is missing: git pull first" }
}
$Out = "results\confirm_${Dataset}_arch_$Arch" + $(if ($Device -eq "cuda") { "_gpu" } else { "" })
$Selftests = @("SELFTEST_ARCH.json", "SELFTEST_STAGE3B.json", "SELFTEST_STAGE4.json", "SELFTEST_CONFIRM.json", "SELFTEST_GPU.json")
$Slots = 0
if ($Device -eq "cuda") { $env:CUBLAS_WORKSPACE_CONFIG = ":4096:8" }
$Keep = Join-Path $Here "$Out\selftest"
$Backup = Join-Path ([System.IO.Path]::GetTempPath()) ("v3_arch_" + [guid]::NewGuid().ToString("N"))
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
function Invoke-Arch([string]$Step, [int]$W) {
    & $Py v3_arch.py --arch $Arch --dataset $Dataset "--$Step" --workers $W --device $Device --gpu-slots $Slots | Out-Host
    return $LASTEXITCODE
}
Add-Type -Namespace V3AR -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);'
[void][V3AR.Power]::SetThreadExecutionState([uint32]"0x80000001")
$t0 = Get-Date
try {
    Write-Host ("EEMARL v3 encoder study 0.2 (EXPLORATORY), $Arch on $Dataset, PPO update on $Device, on {0}: {1} threads, {2:N1} GB free; workers starts $StartW, cells $CellW, opening $OpenW" -f $env:COMPUTERNAME, $Threads, $FreeGB)
    if ((Invoke-Arch "check" 1) -ne 0) { throw "this study's encoders do not match their records (git pull?)" }
    Invoke-Selftest "test_arch.py" "SELFTEST_ARCH.json"
    Invoke-Selftest "test_stage3b.py" "SELFTEST_STAGE3B.json"
    Invoke-Selftest "test_stage4.py" "SELFTEST_STAGE4.json"
    Invoke-Selftest "test_confirm.py" "SELFTEST_CONFIRM.json"
    if ($Device -eq "cuda") {
        Invoke-Selftest "test_gpu.py" "SELFTEST_GPU.json"
        $ProbeFile = Join-Path $Here "$Out\GPU_PROBE.json"
        & $Py v3_gpu.py --probe --dataset $Dataset --workers $CellW --out $ProbeFile
        if ($LASTEXITCODE -ne 0) { throw "GPU probe FAIL (see $Out\GPU_PROBE.json): the GPU is not used; run without -Device cuda, or tell the study owner" }
        $Probe = Get-Content $ProbeFile -Raw | ConvertFrom-Json
        $Slots = [int]$Probe.slots
        $CellW = [Math]::Min($CellW, [int]$Probe.workers)
        Write-Host ("GPU {0}: {1} of {2} cell workers update on the GPU (about {3:N0} MB each); one update {4:N2} s on the GPU vs {5:N2} s on the CPU; expected training-loop speed-up x{6:N1}" -f $Probe.gpu, $Slots, $CellW, $Probe.mb_per_gpu_process, $Probe.gpu_update_s_expected, $Probe.run_cpu_update_s, $Probe.expected_speedup)
    }
    if ((Invoke-Arch "smoke" 1) -ne 0) { throw "smoke failed" }
    $Final = "results\confirm_${Dataset}_final\starts"
    if ($Arch -eq "gru" -and -not (Test-Path "$Out\starts") -and (Test-Path "$Final\cells")) {
        # the GRU's BC starts are CPU-only and seeded: the confirmation's own starts are what a new run would train
        # (the starts step re-checks their code, teacher and weights file and re-computes the gate)
        New-Item -ItemType Directory -Force -Path "$Out\starts" | Out-Null
        Copy-Item -Recurse "$Final\cells" "$Out\starts\cells"
        Write-Host "starts: the confirmation's GRU starts copied ($Final); the starts step checks them"
    }
    $c = Invoke-Arch "starts" $StartW
    if ($c -eq 2) { throw "start gate FAIL: see $Out\starts\STAGE3B.md (no cell started); tell the study owner" }
    if ($c -ne 0) { throw "the starts failed or were refused (exit $c)" }
    $c = Invoke-Arch "cells" $CellW
    if ($c -eq 4) { throw "the cells finished with problems: run the same command again; if they stay, tell the study owner" }
    if ($c -ne 0) { throw "the cells failed (exit $c)" }
    Write-Host ("TRAINING DONE in {0:N1} min: $Out" -f ((Get-Date) - $t0).TotalMinutes)
    $add = "`"EEMARL v3/$($Out -replace '\\','/')`""
    if ($NoOpen) {
        Write-Host "Commit: git add $add; git commit -m `"EEMARL v3 encoder study: $Arch $Dataset training`"; git pull --no-rebase --no-edit; git push"
        Write-Host "Then, on THIS computer: .\Run-Arch.ps1 -Dataset $Dataset -Arch $Arch"
        return
    }
    $c = Invoke-Arch "open" $OpenW
    if ($c -eq 5) {
        Write-Host "The opening was refused: the GRU's CasinoLimit opening comes first. Training is kept; run the same command after it."
        Write-Host "Commit now: git add $add; git commit -m `"EEMARL v3 encoder study: $Arch $Dataset training`"; git pull --no-rebase --no-edit; git push"
        return
    }
    if ($c -ne 0) { throw "the opening failed (exit $c)" }
    & $Py v3_arch.py --dataset $Dataset --compare
    $add += " `"EEMARL v3/results/encoder_arch`""
    Write-Host ("DONE in {0:N1} min: $Out\CONFIRMATION.md, results\encoder_arch\COMPARE_$Dataset.md" -f ((Get-Date) - $t0).TotalMinutes)
    Write-Host "Commit: git add $add; git commit -m `"EEMARL v3 encoder study: $Arch $Dataset`"; git pull --no-rebase --no-edit; git push"
}
finally {
    foreach ($n in $Selftests) { Restore-Selftest $n }
    Remove-Item -Recurse -Force $Backup -ErrorAction SilentlyContinue
    [void][V3AR.Power]::SetThreadExecutionState([uint32]"0x80000000")
}
