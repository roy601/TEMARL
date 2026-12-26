param([int]$Workers = 4, [ValidateSet('cuda','cpu')][string]$Device = 'cuda')
$ErrorActionPreference = 'Stop'
if ($Workers -lt 1) { throw 'Workers must be positive.' }
$repoDir = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$python = Join-Path $repoDir 'thesis_env\Scripts\python.exe'
if (!(Test-Path -LiteralPath $python)) { throw 'PC1 thesis_env Python is missing.' }
$runner = Join-Path $PSScriptRoot 'run_cage.py'
$env:PILOT_THREADS = '1'
$env:PYTHONIOENCODING = 'utf-8'
$env:CUBLAS_WORKSPACE_CONFIG = ':4096:8'
Push-Location -LiteralPath $repoDir
try {
    foreach ($stage in @('selftest','preflight','audit','smoke','run','verify','summary')) {
        Write-Host "`n>>> CAGE-INSPIRED CAM-LDS PILOT: $stage" -ForegroundColor Cyan
        $arguments = @($stage,'--device',$Device)
        if ($stage -eq 'run') { $arguments += @('--workers', "$Workers") }
        if ($stage -eq 'verify') { $arguments += '--rerun' }
        & $python -u $runner @arguments
        if ($LASTEXITCODE -ne 0) {
            throw "Stopped at $stage. Keep all outputs and send this stage's error. Do not delete results."
        }
    }
    Write-Host '`nALL 24 CELLS COMPLETE AND FULL EVALUATION REPLAY VERIFIED.' -ForegroundColor Green
    Write-Host (Join-Path $PSScriptRoot 'results\SUMMARY.md')
}
finally { Pop-Location }
