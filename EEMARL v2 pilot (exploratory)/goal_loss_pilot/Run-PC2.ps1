& {
    $ErrorActionPreference = "Stop"
    $repoDir = "C:\Users\CMR\TEMARL"
    Set-Location -LiteralPath $repoDir

    git pull --no-rebase --no-edit --no-ff
    if ($LASTEXITCODE -ne 0) { throw "Pull/merge stopped. Send the output; do not reset or delete results." }
    git log -1 --oneline

    $pilotPython = Join-Path $repoDir ".venv\Scripts\python.exe"
    if (!(Test-Path -LiteralPath $pilotPython)) { throw "PC 2's .venv Python was not found." }
    Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
    . (Join-Path $repoDir ".venv\Scripts\Activate.ps1")
    $env:PILOT_THREADS = "1"

    $pilotDir = Join-Path $repoDir "EEMARL v2 pilot (exploratory)\goal_loss_pilot"
    $pilotScript = Join-Path $pilotDir "run_goal_loss.py"
    Set-Location -LiteralPath $pilotDir

    foreach ($stage in @("selftest", "preflight", "smoke", "run", "verify")) {
        Write-Host "`n>>> GOAL-LOSS PILOT: $stage" -ForegroundColor Cyan
        $stageArguments = @($stage, "--device", "cuda")
        if ($stage -eq "run") { $stageArguments += @("--workers", "4") }
        if ($stage -eq "verify") { $stageArguments += "--require-actor" }
        & $pilotPython -u $pilotScript @stageArguments
        if ($LASTEXITCODE -ne 0) { throw "Stopped at $stage. Send the output above." }
    }

    Write-Host "`n20-CELL GOAL-LOSS PILOT COMPLETED AND VERIFIED." -ForegroundColor Green
    Get-Content -LiteralPath (Join-Path $pilotDir "results\SUMMARY.md")
}
