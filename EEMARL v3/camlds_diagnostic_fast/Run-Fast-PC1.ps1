param(
    [string]$Python = '',
    [ValidateSet('cuda','cpu')][string]$Device = 'cuda',
    [ValidateRange(1,64)][int]$Workers = 4,
    [switch]$PushResults,
    [switch]$VerifyOnly
)
$ErrorActionPreference = 'Stop'
$fast = $PSScriptRoot
$pilot = Join-Path (Split-Path $fast) 'camlds_diagnostic'
$runner = Join-Path $fast 'run_fast.py'
$repo = Split-Path (Split-Path $pilot)
Set-Location -LiteralPath $repo
if (!$Python) {
    $candidates = @((Join-Path $repo 'thesis_env\Scripts\python.exe'), (Join-Path $repo '.venv\Scripts\python.exe'))
    if ($env:VIRTUAL_ENV) { $candidates = @((Join-Path $env:VIRTUAL_ENV 'Scripts\python.exe')) + $candidates }
    $Python = $candidates | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
}
if (!$Python -or !(Test-Path -LiteralPath $Python -PathType Leaf)) { throw 'Python environment missing. Supply -Python with its full path.' }
if ($env:RN_CONFIG) { throw 'Remove RN_CONFIG before running this study.' }
$env:PILOT_THREADS = '1'
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:CUBLAS_WORKSPACE_CONFIG = ':4096:8'
$lock = $null
try {
    $lock = [System.IO.File]::Open((Join-Path $pilot '.running.lock'), 'OpenOrCreate', 'ReadWrite', 'None')
    & $Python -u $runner fasttest --device $Device
    if ($LASTEXITCODE -ne 0) { throw 'Acceleration equivalence test failed. Original outputs retained; do not run fast mode.' }
    $stages = @('selftest','preflight','smoke','encoders','audit','run','verify','report')
    if ($VerifyOnly) { $stages = @('verify','report') }
    foreach ($stage in $stages) {
        Write-Host "`n>>> ALL-SCENARIO DIAGNOSTIC: $stage" -ForegroundColor Cyan
        & $Python -u $runner $stage --device $Device --workers $Workers
        if ($LASTEXITCODE -ne 0) { throw "Stopped at $stage. Keep all files; rerun the same command to resume. Nothing automatically pushed." }
    }
    Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $pilot 'results\SUMMARY.md')
    if ($PushResults) {
        $branch = (git branch --show-current).Trim()
        if ($LASTEXITCODE -ne 0 -or $branch -ne 'main') { throw 'Auto-push requires branch main.' }
        git diff --cached --quiet
        if ($LASTEXITCODE -ne 0) { throw 'Other staged files exist. Results are retained; commit those separately before auto-push.' }
        $proof = Get-Content -Raw -LiteralPath (Join-Path $pilot 'results\VERIFY.json') | ConvertFrom-Json
        if (!$proof.passed -or !$proof.full_replay -or $proof.cells -ne 168) { throw 'Verification is incomplete.' }
        $prefix = 'EEMARL v3/camlds_diagnostic/results/'
        $files = @($proof.hashes.PSObject.Properties.Name) + @('VERIFY.json','SUMMARY.md','DIAGNOSIS.md','summary.json')
        foreach ($relative in $files) {
            $file = Join-Path (Join-Path $pilot 'results') $relative
            if ((Get-Item -LiteralPath $file).Length -ge 95MB) { throw "Artifact too large for ordinary Git: $file. No files deleted." }
            git -c core.fsmonitor=false add -f -- ($prefix + $relative)
            if ($LASTEXITCODE -ne 0) { throw "Staging failed: $relative" }
        }
        git diff --cached --quiet
        $status = $LASTEXITCODE
        if ($status -eq 1) {
            git -c core.fsmonitor=false commit -m 'Save all-scenario CAM-LDS diagnostic results and frozen encoder/policy weights'
            if ($LASTEXITCODE -ne 0) { throw 'Commit failed; all results remain local.' }
        } elseif ($status -ne 0) { throw 'Cannot inspect staged results.' }
        git -c gc.auto=0 -c maintenance.auto=false pull --no-rebase --no-edit origin main
        if ($LASTEXITCODE -ne 0) { throw 'Pull/merge stopped. Do not reset or delete results.' }
        # A merge must not silently change the environment or invalidate the verified source identity.
        & $Python -u $runner report --device $Device
        if ($LASTEXITCODE -ne 0) { throw 'Source/artifacts changed during merge. Reverify before pushing.' }
        git push origin main
        if ($LASTEXITCODE -ne 0) { throw 'Push failed. The local commit and all files are retained.' }
        git log -1 --oneline
        Write-Host 'VERIFIED DIAGNOSTIC RESULTS AND MODEL WEIGHTS PUSHED.' -ForegroundColor Green
    }
} finally {
    if ($null -ne $lock) { $lock.Dispose() }
}
