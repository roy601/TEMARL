param([string]$Python='', [switch]$PushResults)
$ErrorActionPreference='Stop'
$repoDir=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
Set-Location -LiteralPath $repoDir
if (!$Python) {
    $candidates=@()
    if ($env:VIRTUAL_ENV) { $candidates+=Join-Path $env:VIRTUAL_ENV 'Scripts\python.exe' }
    $candidates+=@((Join-Path $repoDir 'thesis_env\Scripts\python.exe'),(Join-Path $repoDir '.venv\Scripts\python.exe'))
    $Python=$candidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
}
if (!$Python -or !(Test-Path -LiteralPath $Python)) { throw 'Give -Python pointing to your environment python.exe.' }
Remove-Item Env:RN_CONFIG -ErrorAction SilentlyContinue
$env:PILOT_THREADS='1'
$env:PYTHONIOENCODING='utf-8'
$env:PYTHONDONTWRITEBYTECODE='1'
$runner=Join-Path $PSScriptRoot 'run_diagnosis.py'
foreach ($stage in @('selftest','run','verify','report')) {
    Write-Host "`n>>> CHAIN DIAGNOSIS: $stage" -ForegroundColor Cyan
    & $Python -u $runner $stage
    if ($LASTEXITCODE -ne 0) { throw "Stopped at $stage. Keep all files and send the last output." }
}
Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $PSScriptRoot 'results\SUMMARY.md')
if ($PushResults) {
    $relative='EEMARL v3/role_network_chain_diagnosis/results'
    $branch=[string](git branch --show-current)
    if ($LASTEXITCODE -ne 0 -or $branch.Trim() -ne 'main') { throw 'Auto-push needs main; results remain saved.' }
    git diff --cached --quiet
    if ($LASTEXITCODE -ne 0) { throw 'Other staged changes exist. Results remain saved.' }
    git add -- $relative
    if ($LASTEXITCODE -ne 0) { throw 'Staging failed.' }
    git diff --cached --quiet -- $relative
    $change=$LASTEXITCODE
    if ($change -eq 1) {
        git commit -m 'Save matched fixed lure_file vs coordination chain diagnosis with full verification' -- $relative
        if ($LASTEXITCODE -ne 0) { throw 'Commit failed; results remain saved.' }
    } elseif ($change -ne 0) { throw 'Could not inspect changes.' }
    git -c gc.auto=0 -c maintenance.auto=false pull --no-rebase --no-edit origin main
    if ($LASTEXITCODE -ne 0) { throw 'Pull stopped. Keep the result commit.' }
    # Reject a merge that changed either the parent world or diagnosis before publishing.
    & $Python -u $runner report
    if ($LASTEXITCODE -ne 0) { throw 'Code or results changed during pull. Inspect before pushing.' }
    git push origin main
    if ($LASTEXITCODE -ne 0) { throw 'Push failed; result commit remains local.' }
    Write-Host 'VERIFIED CHAIN DIAGNOSIS PUSHED.' -ForegroundColor Green
}
