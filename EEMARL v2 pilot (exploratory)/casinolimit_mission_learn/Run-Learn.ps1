param([int]$Workers = 12, [switch]$Open)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if ($Open) {
    Write-Host "`n>>> CL MISSION LEARNING: open held-out attackers" -ForegroundColor Cyan
    python -u ml_run.py open --confirm-open OPEN-CL-MISSION
    if ($LASTEXITCODE -ne 0) { throw 'open failed: keep the results folder and send the output' }
    Write-Host "`nHELD-OUT EVALUATED. Push results/ (HELDOUT.md, HELDOUT.json, HELDOUT_OPENED.json)." -ForegroundColor Green
    exit 0
}
foreach ($stage in @('check', 'train', 'summary')) {
    Write-Host "`n>>> CL MISSION LEARNING: $stage" -ForegroundColor Cyan
    if ($stage -eq 'train') { python -u ml_run.py train --workers $Workers } else { python -u ml_run.py $stage }
    if ($LASTEXITCODE -ne 0) { throw "stopped at ${stage}: keep the results folder and send the output" }
}
Write-Host "`nTRAINING COMPLETE (development summary only). Push results/; open held-out attackers only on the study owner's word (-Open)." -ForegroundColor Green
