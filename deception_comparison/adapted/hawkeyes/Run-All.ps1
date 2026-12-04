param(
    [int]$Workers = 20,
    [ValidateSet("ungated", "gated")]
    [string]$Arm = "ungated",
    [ValidateSet("cpu", "cuda")]
    [string]$Device = "cpu"
)

$ErrorActionPreference = "Stop"
$folder = Split-Path -Parent $MyInvocation.MyCommand.Path
$repo = (Resolve-Path (Join-Path $folder "..\..\..")).Path
Set-Location -LiteralPath $repo

Write-Host "[1/5] Checking Python and repository..."
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw "Python was not found. Activate the TEMARL environment first."
}
python -c "import torch, numpy; print('Python dependencies OK'); print('PyTorch', torch.__version__)"
if ($LASTEXITCODE -ne 0) { throw "Python dependencies are missing. Run: pip install -r camlds_real_full_arch\requirements.txt" }

Write-Host "[2/5] Verifying frozen CAM-LDS files (CasinoLimit's are verified on every load)..."
python camlds_real_full_arch\spec_d1.py
if ($LASTEXITCODE -ne 0) { throw "Frozen CAM-LDS verification failed. Do not run against changed files." }

Write-Host "[3/5] Running unit tests and smoke tests (both worlds)..."
python -m unittest discover -s deception_comparison\adapted\hawkeyes\tests
if ($LASTEXITCODE -ne 0) { throw "Hawkeyes unit tests failed." }

# gated arm: CAM-LDS only (CasinoLimit has no target zone)
$worlds = if ($Arm -eq "gated") { @("camlds") } else { @("camlds", "casinolimit") }
Write-Host "[4/5] Training missing $Arm cells: $($worlds -join ', ') (safe to stop with Ctrl+C and resume)..."
foreach ($world in $worlds) {
    python -u deception_comparison\adapted\hawkeyes\run_hawkeyes.py run --world $world --arm $Arm --workers $Workers --device $Device
    if ($LASTEXITCODE -ne 0) { throw "Training stopped or failed ($world). Completed cells are preserved; rerun this script to resume." }
}

Write-Host "[5/5] Producing the matched comparisons..."
foreach ($world in $worlds) {
    python deception_comparison\adapted\hawkeyes\run_hawkeyes.py compare --world $world --arm $Arm
    if ($LASTEXITCODE -ne 0) { throw "Comparison generation failed ($world); do not delete completed cells." }
}

Write-Host "FINISHED ($Arm): deception_comparison\adapted\hawkeyes\results_v1.0\COMPARISON_<world>_$Arm.txt. Push results_v1.0 (model.pt files stay local)."
