param(
    [ValidateRange(1,12)][int]$Workers = 4,
    [ValidateSet('cuda','cpu')][string]$Device = 'cuda',
    [string]$Python = '',
    [switch]$PushResults
)
$ErrorActionPreference = 'Stop'
$repoDir = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
Set-Location -LiteralPath $repoDir
if (!$Python) {
    $candidates = @()
    if ($env:VIRTUAL_ENV) { $candidates += Join-Path $env:VIRTUAL_ENV 'Scripts\python.exe' }
    foreach ($name in @('thesis_env','.venv','thesis_venv')) {
        $candidates += Join-Path $repoDir "$name\Scripts\python.exe"
    }
    $Python = $candidates | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
    if (!$Python) { $Python = (Get-Command python -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source }
}
$env:PILOT_THREADS = '1'
$runner = Join-Path $PSScriptRoot 'run_bc.py'
$relative = 'EEMARL v3/aarf_bc_pilot/results'
function Stage([string]$Name, [string[]]$Extra=@()) {
    Write-Host ">>> BC PILOT $Name" -ForegroundColor Cyan
    & $Python -u $runner $Name --device $Device @Extra
    if ($LASTEXITCODE -ne 0) { throw "Stopped at $Name. Results retained. Send the last terminal output." }
}
function Publish([string]$Message) {
    if (!$PushResults) { return }
    git add -- $relative
    if ($LASTEXITCODE -ne 0) { throw 'Staging results failed.' }
    git diff --cached --quiet -- $relative
    $diffCode = $LASTEXITCODE
    if ($diffCode -eq 1) {
        git commit -m $Message -- $relative
        if ($LASTEXITCODE -ne 0) { throw 'Commit failed. Results saved locally.' }
    } elseif ($diffCode -ne 0) { throw 'Staged result check failed.' }
    git push origin main
    if ($LASTEXITCODE -ne 0) { throw 'Push failed. Result commit retained locally.' }
    git log -1 --oneline
}
if ($PushResults) {
    $branch = git branch --show-current
    if ($LASTEXITCODE -ne 0 -or $branch -ne 'main') { throw 'Auto-push requires main.' }
    git diff --cached --quiet
    if ($LASTEXITCODE -ne 0) { throw 'Other staged changes present. Preserve them before running with -PushResults.' }
}
foreach ($name in @('selftest','preflight','probe','clone')) { Stage $name }
& $Python -u $runner gate --device $Device
$gateExit = $LASTEXITCODE
if ($gateExit -ne 0 -and $gateExit -ne 3) { throw 'BC gate replay failed. Results retained.' }
Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'results\GATE.md')
if ($gateExit -eq 3) {
    Write-Host 'BC gate failed. All PPO cells skipped.' -ForegroundColor Yellow
    Publish 'Record failed role-network cloning gate and actors'
    return
}

Stage 'smoke'
Stage 'run' -Extra @('--workers',[string]$Workers)
Stage 'verify'
Stage 'summary'
Publish 'Save verified 24-cell role-network BC pilot, controls and weights'
Write-Host '24 CELLS VERIFIED. See results/SUMMARY.md' -ForegroundColor Green
