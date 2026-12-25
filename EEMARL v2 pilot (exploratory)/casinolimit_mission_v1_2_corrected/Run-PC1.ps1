param([int]$Workers = 4)
$ErrorActionPreference = 'Stop'
if ($Workers -lt 1) { throw 'Workers must be positive.' }
$repoDir = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$pilotPython = Join-Path $repoDir 'thesis_env\Scripts\python.exe'
if (!(Test-Path -LiteralPath $pilotPython)) { throw 'PC1 thesis_env Python was not found.' }
$env:PYTHONIOENCODING = 'utf-8'
Push-Location -LiteralPath $PSScriptRoot
try {
    & $pilotPython -m unittest test_mission -q
    if ($LASTEXITCODE -ne 0) { throw 'Corrected mission tests failed.' }
    foreach ($split in @('val','test')) {
        & $pilotPython -u frontier.py run --split $split --workers $Workers
        if ($LASTEXITCODE -ne 0) { throw "Rule audit failed on $split. Partial results are retained." }
        & $pilotPython -u frontier.py verify --split $split --workers $Workers
        if ($LASTEXITCODE -ne 0) { throw "Full replay verification failed on $split." }
        & $pilotPython -u frontier.py report --split $split
        if ($LASTEXITCODE -ne 0) { throw "Diagnostic report failed on $split." }
    }
    & $pilotPython -u fixed_test.py
    if ($LASTEXITCODE -ne 0) { throw 'Fixed test report failed.' }
    & $pilotPython -u fixed_test.py --verify
    if ($LASTEXITCODE -ne 0) { throw 'Fixed report verification failed.' }
    Get-Content -Raw -Encoding UTF8 -LiteralPath 'results\TEST_FIXED.md'
    Write-Host 'CORRECTED AUDIT COMPLETE: ALL 96 ATTACKERS AND ALL CONFIGURATIONS REPLAY-VERIFIED' -ForegroundColor Green
}
finally { Pop-Location }
