# P1 study, step 1: why attacks reach their goal (the 400 multi-front actors + the privileged rule), and the goal
# probes of the 50 multi-front encoders (information only). PC 1 ONLY: it needs the multi-front actor.pt files and
# encoders, which are not in git. CPU only. Development data only; no held-out run is read.
# Independent of the pilot (Run-Pilot.ps1); the two write different folders. Paste again after any stop.
param([int]$Workers = 12)
$ErrorActionPreference = 'Stop'
$repoDir = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
Set-Location -LiteralPath $repoDir
$py = Join-Path $repoDir '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $py)) { $py = 'python' }
$env:PILOT_THREADS = '1'
$env:PYTHONIOENCODING = 'utf-8'
$cli = Join-Path $PSScriptRoot 'p1.py'
function Step([string[]]$a) {
    Write-Host "`n>>> P1 STUDY: $($a -join ' ')" -ForegroundColor Cyan
    & $py -u $cli @a
    if ($LASTEXITCODE -ne 0) { throw "Stopped at: $($a[0]). Nothing is lost; fix the reported error and paste the command again." }
}
Step @('selftest', '--workers', '6')
Step @('diagnose', '--workers', "$Workers")
Step @('probes', '--part', 'production', '--workers', "$Workers")
Write-Host "`nP1 STUDY STEP 1 COMPLETE. No held-out run was read. Push the results, then paste results/diagnosis/SUMMARY.md." -ForegroundColor Green
