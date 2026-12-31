# Role network (corrected world), full CAM-LDS run on PC 1: 3 folds x seeds 10-19 x 4 arms = 120 cells.
#   .\Run-PC1.ps1                      stops after the audit if the coordination gate fails (the default, by design)
#   .\Run-PC1.ps1 -IgnoreGate          exploratory run past a failed gate (the study owner's decision)
#   .\Run-PC1.ps1 -PushResults         also commit + push the results (never weights: *.pt stay on this PC)
# The same command resumes after an interruption (finished encoders, clones, cells and updates are kept).
param(
    [ValidateRange(1,28)][int]$Workers = 20,
    [ValidateSet('cuda','cpu')][string]$Device = 'cuda',
    [string]$Python = '',
    [switch]$IgnoreGate,
    [switch]$AuditOnly,
    [switch]$PushResults
)
$ErrorActionPreference = 'Stop'
$repoDir = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
Set-Location -LiteralPath $repoDir
$need = if ($Device -eq 'cuda') { 'import numpy, scipy, torch; assert torch.cuda.is_available()' } else { 'import numpy, scipy, torch' }
function Test-Python([string]$Candidate) {
    $ErrorActionPreference = 'Continue'
    try { & $Candidate -c $need *> $null; return ($LASTEXITCODE -eq 0) } catch { return $false }
}
$candidates = if ($Python) { @($Python) } else {
    @($(if ($env:VIRTUAL_ENV) { Join-Path $env:VIRTUAL_ENV 'Scripts\python.exe' }),
      (Join-Path $repoDir 'thesis_env\Scripts\python.exe'), (Join-Path $repoDir '.venv\Scripts\python.exe'), 'python') |
        Where-Object { $_ }
}
$Python = $null
foreach ($c in $candidates) { if (Test-Python $c) { $Python = $c; break } }
if (!$Python) { throw "No python with numpy, scipy and torch$(if ($Device -eq 'cuda') { ' (with CUDA)' }) (tried: $($candidates -join ', ')). Give -Python, or -Device cpu." }
# one thread per worker; workers capped by the CPU threads (2 kept free) and the free memory (~1.5 GB per worker)
$threads = [Environment]::ProcessorCount
$freeGB = (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB
$cap = [int][Math]::Max(1, [Math]::Min($threads - 2, [Math]::Floor($freeGB / 1.5)))
if ($Workers -gt $cap) { Write-Host "Workers $Workers -> $cap (threads $threads, free memory $([Math]::Round($freeGB,1)) GB)" -ForegroundColor Yellow; $Workers = $cap }
$env:PILOT_THREADS = '1'
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:CUBLAS_WORKSPACE_CONFIG = ':4096:8'                         # deterministic cuBLAS (exact replay on the GPU)
Remove-Item Env:RN_CONFIG -ErrorAction SilentlyContinue          # the study config only (preview.json is for development)
$runner = Join-Path $PSScriptRoot 'run_rn.py'
$results = Join-Path $PSScriptRoot 'results_v11'
$relative = 'EEMARL v3/role_network_full/results_v11'
$gateFlag = @(); if ($IgnoreGate) { $gateFlag = @('--ignore-gate') }

function Stage([string]$Name, [string[]]$Extra = @(), [int[]]$Allowed = @(0)) {
    Write-Host "`n>>> ROLE NETWORK FULL: $Name" -ForegroundColor Cyan
    & $Python -u $runner $Name --device $Device @gateFlag @Extra | Out-Host
    $code = $LASTEXITCODE
    if ($Allowed -notcontains $code) { throw "Stopped at $Name (exit $code). Every result so far is kept. Send the last lines." }
    return $code
}
function Publish([string]$Message) {
    if (!$PushResults) { return }
    Set-Location -LiteralPath $repoDir
    $branch = [string](git branch --show-current)
    if ($LASTEXITCODE -ne 0 -or $branch.Trim() -ne 'main') { throw 'Auto-push needs the main branch. Results stay saved here.' }
    git add -- $relative
    if ($LASTEXITCODE -ne 0) { throw 'Could not stage the results. They stay saved here.' }
    $weights = git diff --cached --name-only -- $relative | Where-Object { $_ -match '\.pt$' }
    if ($weights) { git reset -q -- $relative; throw 'Weights (*.pt) were about to be committed; nothing was committed.' }
    git diff --cached --quiet -- $relative
    $diffCode = $LASTEXITCODE
    if ($diffCode -eq 1) {
        git commit -m $Message -- $relative
        if ($LASTEXITCODE -ne 0) { throw 'Commit failed. Results stay saved here.' }
    } elseif ($diffCode -ne 0) { throw 'Could not inspect the staged results.' }
    git -c gc.auto=0 -c maintenance.auto=false pull --no-rebase --no-edit origin main
    if ($LASTEXITCODE -ne 0) { throw 'Pull/merge stopped. The result commit is kept here; do not reset or delete it.' }
    & $Python -u $runner identity --device $Device | Out-Host  # a teammate's pull must not have changed the code
    if ($LASTEXITCODE -ne 0) { throw 'The code changed in the pull. The result commit is kept here; inspect before pushing.' }
    git push origin main
    if ($LASTEXITCODE -ne 0) { throw 'Push failed. The result commit is kept here; retry: git push origin main' }
    git log -1 --oneline
    Write-Host 'RESULTS PUSHED (no weights).' -ForegroundColor Green
}
if ($PushResults) {
    $branch = [string](git branch --show-current)
    if ($LASTEXITCODE -ne 0 -or $branch.Trim() -ne 'main') { throw 'Auto-push needs the main branch.' }
    git diff --cached --quiet
    if ($LASTEXITCODE -ne 0) { throw 'Other staged changes are present. Keep them out (git restore --staged) and retry.' }
}

$start = Get-Date
Write-Host "Python $Python | device $Device | workers $Workers" -ForegroundColor Cyan
Stage 'selftest' | Out-Null
$auditCode = Stage 'audit' -Allowed @(0, 3)
Select-String -LiteralPath (Join-Path $results 'AUDIT.md') -Pattern 'feasibility gate' -Encoding UTF8 | ForEach-Object { $_.Line }
if ($auditCode -eq 3 -and !$IgnoreGate) {
    Write-Host "`nCOORDINATION GATE FAILED in the corrected world: training was not started (by design)." -ForegroundColor Yellow
    Write-Host "Full table: $results\AUDIT.md   An exploratory run past the gate: .\Run-PC1.ps1 -IgnoreGate" -ForegroundColor Yellow
    Publish 'Role network full CAM-LDS: corrected-world feasibility audit, coordination gate failed'
    return
}
if ($AuditOnly) {
    Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $results 'AUDIT.md')
    Publish 'Role network v1.1: coordination audit and full replay (no training)'
    return
}
Stage 'encoders' -Extra @('--workers', [string]$Workers) | Out-Null
Stage 'preflight' | Out-Null
$cloneCode = Stage 'clone' -Extra @('--workers', [string]$Workers) -Allowed @(0, 3)
if ($cloneCode -eq 3) {
    Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $results 'GATE.md')
    Write-Host 'CLONING GATE FAILED: no PPO cell was started.' -ForegroundColor Yellow
    Publish 'Role network full CAM-LDS: audit and failed cloning gate'
    return
}
Stage 'gate' | Out-Null
Stage 'smoke' | Out-Null
Stage 'run' -Extra @('--workers', [string]$Workers) | Out-Null
Stage 'verify' -Extra @('--workers', [string]$Workers) | Out-Null
Stage 'timing' | Out-Null
Stage 'summary' | Out-Null
$hours = [math]::Round(((Get-Date) - $start).TotalHours, 2)
Write-Host "`n120 CELLS TRAINED AND REPLAYED EXACTLY ($hours h). See $results\SUMMARY.md" -ForegroundColor Green
if ($IgnoreGate -and $auditCode -eq 3) { Write-Host 'EXPLORATORY: the coordination gate had failed (AUDIT.md).' -ForegroundColor Yellow }
Publish 'Role network full CAM-LDS: 120 verified cells, matched rules, stress worlds, summary (no weights)'
