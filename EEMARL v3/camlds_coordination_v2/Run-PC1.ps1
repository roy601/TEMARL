<#
camlds_coordination_v2: PC 1 replication of the Stage 1 checks and the Stage 3 no-training audit.
CPU only. It never trains, never opens a held-out test, and never starts Stage 4 or Stage 5.

Order: tests -> claim check -> reward ledger -> audit -> compare with the committed development-PC results.
Outputs go to results\pc1. With -PushResults, only results\pc1 is committed and pushed, and only after every check
passes. The source code must be unchanged by the pull.
#>
param(
    [string]$Python = '',
    [ValidateRange(1,64)][int]$Workers = 20,
    [switch]$PushResults
)
$ErrorActionPreference = 'Stop'
$pilot = $PSScriptRoot
$repo = Split-Path (Split-Path $pilot)
Set-Location -LiteralPath $repo
if (!$Python) {
    $candidates = @((Join-Path $repo 'thesis_env\Scripts\python.exe'), (Join-Path $repo '.venv\Scripts\python.exe'))
    if ($env:VIRTUAL_ENV) { $candidates = @((Join-Path $env:VIRTUAL_ENV 'Scripts\python.exe')) + $candidates }
    $Python = $candidates | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
}
if (!$Python -or !(Test-Path -LiteralPath $Python -PathType Leaf)) { throw 'Python environment missing. Supply -Python with its full path.' }
if ($env:RN_CONFIG) { throw 'Remove RN_CONFIG before running.' }
$env:PILOT_THREADS = '1'; $env:PYTHONIOENCODING = 'utf-8'; $env:PYTHONDONTWRITEBYTECODE = '1'
Remove-Item Env:V2_QUICK -ErrorAction SilentlyContinue
$out = Join-Path $pilot 'results\pc1'
New-Item -ItemType Directory -Force -Path $out | Out-Null
$codeBefore = (& $Python (Join-Path $pilot 'pc1_check.py') codehash).Trim()

Push-Location -LiteralPath $pilot
try {
    Write-Host "`n>>> V2: tests" -ForegroundColor Cyan
    $t = Start-Process -FilePath $Python -ArgumentList @('-m', 'unittest', 'test_world_v2', '-v') -WorkingDirectory $pilot `
        -RedirectStandardOutput (Join-Path $out 'tests_pc1.out') -RedirectStandardError (Join-Path $out 'tests_pc1.log') `
        -NoNewWindow -Wait -PassThru
    Get-Content -Tail 4 -LiteralPath (Join-Path $out 'tests_pc1.log')
    if ($t.ExitCode -ne 0) { throw 'Tests failed (see results\pc1\tests_pc1.log). Nothing pushed.' }
    Write-Host "`n>>> V2: claim check" -ForegroundColor Cyan
    & $Python -u verify_baseline.py --workers $Workers --out (Join-Path $out 'stage1')
    if ($LASTEXITCODE -ne 0) { throw 'Claim check stopped. Nothing pushed.' }
    Write-Host "`n>>> V2: reward ledger" -ForegroundColor Cyan
    & $Python -u ledger.py --workers $Workers --out (Join-Path $out 'stage1')
    if ($LASTEXITCODE -ne 0) { throw 'Ledger stopped. Nothing pushed.' }
    Write-Host "`n>>> V2: Stage 3 audit" -ForegroundColor Cyan
    & $Python -u audit_v2.py --workers $Workers --out (Join-Path $out 'stage3')
    if ($LASTEXITCODE -ne 0) { throw 'Audit stopped. Nothing pushed.' }
    & $Python -u report_v2.py (Join-Path $out 'stage3')
    if ($LASTEXITCODE -ne 0) { throw 'Report failed. Nothing pushed.' }
    Write-Host "`n>>> V2: compare with the development-PC results" -ForegroundColor Cyan
    & $Python -u pc1_check.py record
    if ($LASTEXITCODE -ne 0) { throw 'PC 1 results differ from the committed results. Keep all files; nothing pushed.' }
} finally { Pop-Location }

if ($PushResults) {
    $branch = (git branch --show-current).Trim()
    if ($LASTEXITCODE -ne 0 -or $branch -ne 'main') { throw 'Auto-push requires branch main.' }
    git diff --cached --quiet
    if ($LASTEXITCODE -ne 0) { throw 'Other staged files exist. Results are retained; commit those separately first.' }
    git -c core.fsmonitor=false add -f -- 'EEMARL v3/camlds_coordination_v2/results/pc1'
    if ($LASTEXITCODE -ne 0) { throw 'Staging failed.' }
    git diff --cached --quiet
    if ($LASTEXITCODE -eq 1) {
        git -c core.fsmonitor=false commit -m 'Save PC 1 replication of the camlds_coordination_v2 checks and Stage 3 audit'
        if ($LASTEXITCODE -ne 0) { throw 'Commit failed; results remain local.' }
    }
    git -c gc.auto=0 -c maintenance.auto=false pull --no-rebase --no-edit origin main
    if ($LASTEXITCODE -ne 0) { throw 'Pull/merge stopped. Do not reset or delete results.' }
    $codeAfter = (& $Python (Join-Path $pilot 'pc1_check.py') codehash).Trim()
    if ($codeAfter -ne $codeBefore) { throw 'Source changed during the pull. Rerun this script before pushing.' }
    git push origin main
    if ($LASTEXITCODE -ne 0) { throw 'Push failed. The local commit and all files are retained.' }
    git log -1 --oneline
    Write-Host 'VERIFIED V2 PC 1 RECORD PUSHED.' -ForegroundColor Green
}
