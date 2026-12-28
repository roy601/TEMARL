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
    $candidates = @((Join-Path $repoDir '.venv\Scripts\python.exe'),
                    (Join-Path $repoDir 'thesis_env\Scripts\python.exe'))
    if ($env:VIRTUAL_ENV) { $candidates += Join-Path $env:VIRTUAL_ENV 'Scripts\python.exe' }
    $Python = $candidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
}
if (!$Python -or !(Test-Path -LiteralPath $Python)) { throw 'Python environment not found. Supply -Python with its full path.' }
$env:PILOT_THREADS = '1'
$runner = Join-Path $PSScriptRoot 'run_role.py'
$pilotConfig = Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'config.json') | ConvertFrom-Json
$resultDir = Join-Path $PSScriptRoot $pilotConfig.results_dir
$relative = 'EEMARL v3/aarf_v1_pilot'
function Invoke-RoleStage {
    param([string]$Stage, [string[]]$Extra = @())
    Write-Host "`n>>> ROLE NETWORK: $Stage" -ForegroundColor Cyan
    & $Python -u $runner $Stage --device $Device @Extra
    if ($LASTEXITCODE -ne 0) {
        throw "Stopped at $Stage. All existing results retained. Send the error; no results were auto-pushed."
    }
}
function Publish-RoleResults {
    param([string]$Message)
    if (!$PushResults) { return }
    Set-Location -LiteralPath $repoDir
    $branch = [string](git branch --show-current)
    if ($LASTEXITCODE -ne 0 -or $branch.Trim() -ne 'main') { throw 'Auto-push requires the main branch. Results remain saved locally.' }
    git add -- $relative
    if ($LASTEXITCODE -ne 0) { throw 'Could not stage this pilot. Results remain saved locally.' }
    git diff --cached --quiet -- $relative
    $diffCode = $LASTEXITCODE
    if ($diffCode -eq 1) {
        git commit -m $Message -- $relative
        if ($LASTEXITCODE -ne 0) { throw 'Pilot commit failed. Results remain saved locally.' }
    } elseif ($diffCode -ne 0) { throw 'Could not inspect staged pilot changes.' }
    git -c gc.auto=0 -c maintenance.auto=false pull --no-rebase --no-edit origin main
    if ($LASTEXITCODE -ne 0) { throw 'Pull/merge stopped. Local results and commit are retained; do not reset or delete them.' }
    # A teammate may have changed numerical code while the run was in progress.
    & $Python -u $runner gate --device $Device
    if ($LASTEXITCODE -ne 0 -and $LASTEXITCODE -ne 3) {
        throw 'Source/audit identity changed during pull. Local result commit is retained; inspect before pushing.'
    }
    git push origin main
    if ($LASTEXITCODE -ne 0) { throw 'Push failed. Results and commit are retained locally; retry git push origin main.' }
    git log -1 --oneline
    Write-Host 'PILOT RESULTS AND SAVED POLICY WEIGHTS PUSHED.' -ForegroundColor Green
}
Write-Host "`n>>> READ-ONLY ORIGINAL TRACE ACCOUNTING" -ForegroundColor Cyan
& $Python -u (Join-Path $PSScriptRoot 'inspect_saved.py')
if ($LASTEXITCODE -ne 0) { throw 'Original saved trace integrity/accounting failed. Nothing overwritten.' }
Invoke-RoleStage 'selftest'
Invoke-RoleStage 'preflight'
Invoke-RoleStage 'smoke'
Invoke-RoleStage 'legacy_verify'
Invoke-RoleStage 'audit'
Invoke-RoleStage 'audit_verify'
Write-Host "`n>>> ROLE NETWORK: coordination gate" -ForegroundColor Cyan
& $Python -u $runner gate --device $Device
$gateCode = $LASTEXITCODE
if ($gateCode -eq 3) {
    Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $resultDir 'AUDIT.md')
    Write-Host 'TRAINING SKIPPED: the required coordination benefit was not demonstrated. Audit results are preserved.' -ForegroundColor Yellow
    Publish-RoleResults 'Save role-network v0.2 feasibility audit: unchanged gate not met'
    return
}
if ($gateCode -ne 0) { throw 'Coordination gate could not be verified. Results retained.' }
Invoke-RoleStage 'run' -Extra @('--workers', [string]$Workers)
Invoke-RoleStage 'verify' -Extra @('--rerun')
Invoke-RoleStage 'summary'
Write-Host "`n24 CELLS AND FULL REPLAY VERIFICATION COMPLETED." -ForegroundColor Green
Write-Host (Join-Path $resultDir 'SUMMARY.md')
Publish-RoleResults 'Save role-network v0.2 audit and 24-cell v1 MAPPO IPPO CF pilot weights'
