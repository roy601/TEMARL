<#
camlds_coordination_v3 on PC 1: tests -> frozen rule audit -> full audit replay -> gate -> compare with the committed
development-PC audit -> [three-arm pilot -> full pilot replay] -> report.

It never opens a held-out test and never starts the 12-combination experiment. Training starts ONLY after a verified
gate PASS. A gate FAIL is pushed (with -PushResults) as a verified negative result and the script stops there.
Re-running the same command resumes safely: finished verified stages are skipped and pilot cells resume from their
integrity-checked checkpoints. Outputs and logs: results\pc1 (logs in results\pc1\logs and in every pilot cell).
With -PushResults only verified files under results\pc1 are committed (never resume checkpoints), and only if the
source code is unchanged by the pull.
#>
param(
    [string]$Python = '',
    [ValidateRange(1,64)][int]$Workers = 20,
    [ValidateSet('cpu','cuda')][string]$Device = 'cpu',
    [switch]$PushResults
)
$ErrorActionPreference = 'Stop'
$v3 = $PSScriptRoot
$repo = Split-Path (Split-Path $v3)
Set-Location -LiteralPath $repo
if (!$Python) {
    $candidates = @((Join-Path $repo 'thesis_env\Scripts\python.exe'), (Join-Path $repo '.venv\Scripts\python.exe'))
    if ($env:VIRTUAL_ENV) { $candidates = @((Join-Path $env:VIRTUAL_ENV 'Scripts\python.exe')) + $candidates }
    $Python = $candidates | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
}
if (!$Python -or !(Test-Path -LiteralPath $Python -PathType Leaf)) { throw 'Python environment missing. Supply -Python with its full path.' }
if ($env:RN_CONFIG) { throw 'Remove RN_CONFIG before running.' }
$env:PILOT_THREADS = '1'; $env:PYTHONIOENCODING = 'utf-8'; $env:PYTHONDONTWRITEBYTECODE = '1'
Remove-Item Env:V3_QUICK -ErrorAction SilentlyContinue
$root = Join-Path $v3 'results\pc1'
$rel = 'EEMARL v3/camlds_coordination_v3/results/pc1'
New-Item -ItemType Directory -Force -Path $root | Out-Null
$codeBefore = (& $Python (Join-Path $v3 'run_v3.py') identity | Select-Object -Last 1).Trim()
if ($LASTEXITCODE -ne 0 -or $codeBefore.Length -ne 64) { throw 'Could not compute the code identity.' }

function Invoke-Stage([string]$Stage) {
    Push-Location -LiteralPath $v3
    try {
        & $Python -u run_v3.py $Stage --root $root --workers $Workers --device $Device | Out-Host
        return $LASTEXITCODE
    } finally { Pop-Location }
}

function Push-Verified([string[]]$Files, [string]$Message) {
    $branch = (git branch --show-current).Trim()
    if ($LASTEXITCODE -ne 0 -or $branch -ne 'main') { throw 'Auto-push requires branch main. Results are retained.' }
    git diff --cached --quiet
    if ($LASTEXITCODE -ne 0) { throw 'Other staged files exist. Results are retained; commit those separately first.' }
    $list = Join-Path $root 'logs\push_paths.txt'
    [System.IO.File]::WriteAllLines($list, [string[]]$Files, (New-Object System.Text.UTF8Encoding $false))
    git -c core.fsmonitor=false add -f --pathspec-from-file="$list"
    if ($LASTEXITCODE -ne 0) { throw 'Staging failed. Results are retained.' }
    git diff --cached --quiet
    if ($LASTEXITCODE -eq 1) {
        git -c core.fsmonitor=false commit -m $Message -m 'Verified by the full replay on PC 1 before commit (Run-PC1.ps1).'
        if ($LASTEXITCODE -ne 0) { throw 'Commit failed; results remain local.' }
    }
    git -c gc.auto=0 -c maintenance.auto=false pull --no-rebase --no-edit origin main
    if ($LASTEXITCODE -ne 0) { throw 'Pull/merge stopped. Do not reset or delete results.' }
    $codeAfter = (& $Python (Join-Path $v3 'run_v3.py') identity | Select-Object -Last 1).Trim()
    if ($codeAfter -ne $codeBefore) { throw 'Source changed during the pull. Rerun this script before pushing again.' }
    git push origin main
    if ($LASTEXITCODE -ne 0) { throw 'Push failed. The local commit and all files are retained.' }
    git log -1 --oneline
}

function Get-RelFiles([string]$Folder, [string[]]$Exclude) {
    if (!(Test-Path -LiteralPath $Folder)) { return @() }
    Get-ChildItem -LiteralPath $Folder -Recurse -File | Where-Object {
        $n = $_.Name; -not ($Exclude | Where-Object { $n -like $_ })
    } | ForEach-Object { $rel + '/' + $_.FullName.Substring($root.Length + 1).Replace('\', '/') }
}

Write-Host "`n>>> V3: tests, frozen audit, full replay, gate, report, comparison with the development PC" -ForegroundColor Cyan
if ((Invoke-Stage 'audit-all') -ne 0) { throw 'Audit stage stopped (see results\pc1\logs\run_v3.log). Nothing pushed; nothing trained.' }
$status = (Get-Content -Raw -LiteralPath (Join-Path $root 'STATUS.json') | ConvertFrom-Json).status
Write-Host "Audit status: $status" -ForegroundColor Green
if ($PushResults) {
    $files = @(Get-RelFiles (Join-Path $root 'audit') @('hashes.json.gz')) + @(Get-RelFiles (Join-Path $root 'logs') @('push_paths.txt'))
    $files += @('selftest.json', 'REPORT.md', 'COMPARE_DEV.json', 'STATUS.json') | ForEach-Object { "$rel/$_" }
    Push-Verified $files 'Save the verified PC 1 camlds_coordination_v3 audit and gate decision'
    Write-Host 'VERIFIED V3 AUDIT PUSHED.' -ForegroundColor Green
}
if ($status -notlike 'AUDIT_PASS_VERIFIED*') {
    Write-Host 'Gate FAIL: verified negative result. No training was started (see results\pc1\audit\STOP.json).' -ForegroundColor Yellow
    return
}

Write-Host "`n>>> V3: gate PASS -> three-arm pilot (MAPPO, MAPPO_CF, IPPO), then full replay" -ForegroundColor Cyan
if ((Invoke-Stage 'pilot-all') -ne 0) { throw 'Pilot stage stopped (see results\pc1\logs and the cell train.log files). Rerun the same command to resume. Pilot not pushed.' }
$status = (Get-Content -Raw -LiteralPath (Join-Path $root 'STATUS.json') | ConvertFrom-Json).status
if ($status -ne 'PILOT_VERIFIED') { throw "Unexpected status $status. Pilot not pushed." }
if ($PushResults) {
    $files = @(Get-RelFiles (Join-Path $root 'pilot') @('resume*')) + @(Get-RelFiles (Join-Path $root 'logs') @('push_paths.txt'))
    $files += @('REPORT.md', 'STATUS.json') | ForEach-Object { "$rel/$_" }
    Push-Verified $files 'Save the verified PC 1 camlds_coordination_v3 three-arm pilot (weights, curves, evaluations)'
    Write-Host 'VERIFIED V3 PILOT PUSHED.' -ForegroundColor Green
}
