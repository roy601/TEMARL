# EEMARL v3, Stage 0 checks + Stage 1 headroom (development data only; no evaluation run is read).
# Any computer with the repository and its Python environment. CPU only, about 15 minutes with 6 workers.
#   .\Run-Headroom.ps1 -Workers 8
# The results are written to results\headroom\<dataset>_<goal>\. If they were already committed, `git status` after this
# run shows no change when the numbers reproduce exactly.
param([int]$Workers = 6)
$ErrorActionPreference = "Stop"
$Here = $PSScriptRoot
$Root = Split-Path -Parent $Here
$Py = Join-Path $Root "thesis_env\Scripts\python.exe"
if (-not (Test-Path $Py)) { $Py = "python" }
Set-Location $Here

& $Py test_v3.py
if ($LASTEXITCODE -ne 0) { throw "EEMARL v3 selftest failed" }

& $Py v3_headroom.py --dataset camlds --workers $Workers
if ($LASTEXITCODE -ne 0) { throw "headroom camlds failed" }

foreach ($g in @("privesc", "arrival", "none", "all")) {
    & $Py v3_headroom.py --dataset casinolimit --goal $g --workers $Workers
    if ($LASTEXITCODE -ne 0) { throw "headroom casinolimit $g failed" }
}
Write-Host "STAGE 1 DONE: see results\headroom\*\HEADROOM.md"
