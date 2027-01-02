# EEMARL v3 CasinoLimit positive control 0.1 (PROTOCOL.md): exploratory, development data (CL1/CL4 select runs).
# Each computer runs its own seeds; a (fold, seed) pair never crosses computers.
#   PC 1:  .\Run-PositiveControl.ps1 -Tag pc1 -Seeds 10-14
#   PC 2:  .\Run-PositiveControl.ps1 -Tag pc2 -Seeds 15-19
#   then (either computer, after BOTH pushed):  .\Run-PositiveControl.ps1 -Report
# Steps: 1 checks (test_pc_actor.py, ~1 min)  2 GPU probe if this computer has CUDA (v3_gpu.py --probe; every cell
# worker then updates on the GPU, at most the probe's number of workers)  3 BC starts of comparator (a) (10 per
# computer, CasinoLimit starts need 3.5 GB each) + their gate + teacher check  4 the cells (control and pact arm per
# (fold, seed), 20 per computer)  5 the commit line. Finished work is kept: after a stop run the same command again.
# The computer is kept awake. Python: -Python, else the active venv, else <repo>\thesis_env, else <repo>\.venv, else python.
[CmdletBinding()]
param([string]$Tag = "", [string]$Seeds = "", [int]$Workers = 0, [int]$StartWorkers = 0, [string]$Python = "",
      [ValidateSet("auto", "cpu", "cuda")][string]$Device = "auto", [switch]$Report, [string]$Tags = "pc1,pc2")
$ErrorActionPreference = "Stop"
$Here = $PSScriptRoot
$V3 = Split-Path -Parent $Here
$Root = Split-Path -Parent $V3
function Test-Python([string]$Candidate) {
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
if (-not $Py) { throw "no python with numpy, scipy and torch found (tried: $($Candidates -join ', ')); give -Python" }
Set-Location $Here
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:PYTHONIOENCODING = "utf-8"
if (-not (Select-String -Path "pc_actor.py" -Pattern '^VERSION = "EEMARL v3 CasinoLimit positive control 0\.1 ' -Quiet)) {
    throw "pc_actor.py is not positive control 0.1 (git pull?)"
}
foreach ($p in @("..\results\standing_zones_cl\STANDING_ZONES_CL.json", "..\results\headroom\casinolimit_privesc\HEADROOM.json",
                 "..\results\encoder\casinolimit\CL1\weights.npz", "..\results\encoder\casinolimit\CL4\weights.npz")) {
    if (-not (Test-Path $p)) { throw "$p is missing: git pull first" }
}
Add-Type -Namespace V3PC -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);'
[void][V3PC.Power]::SetThreadExecutionState([uint32]"0x80000001")
$t0 = Get-Date
try {
    if ($Report) {
        & $Py pc_actor.py --report --tags $Tags
        if ($LASTEXITCODE -ne 0) { throw "the report found problems (see REPORT.md, 'Problems')" }
        Write-Host "REPORT: EEMARL v3\cl_positive_control\results\REPORT.md"
        Write-Host "Commit: git add `"EEMARL v3/cl_positive_control/results/REPORT.md`" `"EEMARL v3/cl_positive_control/results/REPORT.json`"; git commit -m `"CasinoLimit positive control: report`"; git pull --no-rebase --no-edit; git push"
        return
    }
    if ($Tag -notmatch '^[A-Za-z0-9_-]+$') { throw "-Tag is needed (pc1 or pc2): letters, digits, - and _ only" }
    if (-not $Seeds) { throw "-Seeds is needed (PC 1: 10-14, PC 2: 15-19)" }
    $nSeeds = 0
    foreach ($part in $Seeds.Split(",")) {
        if ($part -match '^\s*(\d+)\s*-\s*(\d+)\s*$') { $nSeeds += [int]$Matches[2] - [int]$Matches[1] + 1 } elseif ($part.Trim()) { $nSeeds += 1 }
    }
    $Threads = [Environment]::ProcessorCount
    $FreeGB = (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB
    function Get-Workers([double]$PerGB, [int]$Jobs) {
        return [int][Math]::Max(1, [Math]::Min([Math]::Min($Threads - 2, $Jobs), [Math]::Floor($FreeGB / $PerGB)))
    }
    $StartW = if ($StartWorkers -gt 0) { $StartWorkers } else { Get-Workers 3.5 (2 * $nSeeds) }
    $CellW = if ($Workers -gt 0) { $Workers } else { Get-Workers 1.5 (4 * $nSeeds) }
    $Dev = $Device
    if ($Dev -eq "auto") {
        & $Py -c "import sys, torch; sys.exit(0 if torch.cuda.is_available() else 1)" *> $null
        $Dev = if ($LASTEXITCODE -eq 0) { "cuda" } else { "cpu" }
    }
    $Out = "results\$Tag"
    New-Item -ItemType Directory -Force -Path $Out | Out-Null
    Write-Host ("CasinoLimit positive control on {0}: {1} threads, {2:N1} GB free, device {3}; python {4}; seeds {5}" -f $env:COMPUTERNAME, $Threads, $FreeGB, $Dev, $Py, $Seeds)
    & $Py -c "import sys, numpy, scipy, torch; print('python', sys.version.split()[0], 'numpy', numpy.__version__, 'torch', torch.__version__, 'cuda', torch.cuda.is_available())"
    & $Py test_pc_actor.py --out "$Out\SELFTEST_PC.json"
    if ($LASTEXITCODE -ne 0) { throw "test_pc_actor.py failed (record: $Out\SELFTEST_PC.json): nothing was started" }
    $GpuArgs = @()
    if ($Dev -eq "cuda") {
        $env:CUBLAS_WORKSPACE_CONFIG = ":4096:8"
        $Probe = Join-Path $Here "$Out\GPU_PROBE.json"
        Push-Location $V3
        try { & $Py v3_gpu.py --probe --dataset casinolimit --workers $CellW --out $Probe } finally { Pop-Location }
        if ($LASTEXITCODE -ne 0) { throw "GPU probe FAIL (see $Out\GPU_PROBE.json): run again with -Device cpu, or tell the study owner" }
        $P = Get-Content $Probe -Raw | ConvertFrom-Json
        $Slots = [int]$P.slots
        if ($Slots -lt 1) { throw "the GPU probe gives 0 slots: run with -Device cpu" }
        $CellW = [Math]::Min($CellW, $Slots)      # every cell worker on the GPU (a pair never mixes devices)
        $GpuArgs = @("--device", "cuda", "--gpu-slots", "$Slots")
        Write-Host ("GPU {0}: {1} cell workers, all on the GPU (about {2:N0} MB each); expected speed-up x{3:N1}" -f $P.gpu, $CellW, $P.mb_per_gpu_process, $P.expected_speedup)
    }
    Write-Host "workers: starts $StartW, cells $CellW"
    & $Py pc_actor.py --starts --tag $Tag --seeds $Seeds --workers-starts $StartW
    if ($LASTEXITCODE -eq 2) { throw "start gate or teacher check FAIL: see $Out\starts\STAGE3B.md (no cell started); tell the study owner" }
    if ($LASTEXITCODE -ne 0) { throw "the starts failed" }
    & $Py pc_actor.py --cells --tag $Tag --seeds $Seeds --workers-cells $CellW @GpuArgs
    if ($LASTEXITCODE -eq 4) { throw "some cells finished with problems (see above): run the same command again; if they stay, tell the study owner" }
    if ($LASTEXITCODE -ne 0) { throw "the cells failed" }
    Write-Host ("DONE in {0:N1} min: $Out" -f ((Get-Date) - $t0).TotalMinutes)
    Write-Host "Commit: git add `"EEMARL v3/cl_positive_control/results/$Tag`"; git commit -m `"CasinoLimit positive control: $Tag cells`"; git pull --no-rebase --no-edit; git push"
}
finally {
    [void][V3PC.Power]::SetThreadExecutionState([uint32]"0x80000000")
}
