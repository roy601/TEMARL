& {
    $ErrorActionPreference = "Stop"
    $repoDir = "C:\Users\CMR\TEMARL"
    Set-Location -LiteralPath $repoDir

    git pull --ff-only
    if ($LASTEXITCODE -ne 0) { throw "Git pull failed. Send the output." }
    git log -1 --oneline

    $pilotPython = Join-Path $repoDir ".venv\Scripts\python.exe"
    if (!(Test-Path -LiteralPath $pilotPython)) { throw "PC 2's .venv Python was not found." }
    Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
    . (Join-Path $repoDir ".venv\Scripts\Activate.ps1")
    $env:PILOT_THREADS = "1"

    $pilotDir = Join-Path $repoDir "EEMARL v2 pilot (exploratory)\heuristic_probe"
    $pilotScript = Join-Path $pilotDir "run_heuristic.py"
    Set-Location -LiteralPath $pilotDir

    foreach ($stage in @("selftest", "preflight", "run", "verify")) {
        Write-Host "`n>>> HEURISTIC TEST: $stage" -ForegroundColor Cyan
        & $pilotPython -u $pilotScript $stage --device cuda
        if ($LASTEXITCODE -ne 0) { throw "Stopped at $stage. Send the output above." }
    }

    Write-Host "`nHEURISTIC TEST COMPLETED AND VERIFIED." -ForegroundColor Green
    Get-Content -LiteralPath (Join-Path $pilotDir "results\SUMMARY.md")
}
