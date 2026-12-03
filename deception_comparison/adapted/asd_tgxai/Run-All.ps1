param(
    [ValidateSet("auto", "cpu", "cuda")]
    [string]$Device = "cpu",
    [int]$Workers = 20
)

$ErrorActionPreference = "Stop"
$folder = Split-Path -Parent $MyInvocation.MyCommand.Path
$repo = (Resolve-Path (Join-Path $folder "..\..\..")).Path
Set-Location -LiteralPath $repo

Write-Host "[1/5] Checking Python and repository..."
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw "Python was not found. Activate the TEMARL environment first."
}
python -c "import torch, numpy; print('Python dependencies OK'); print('PyTorch', torch.__version__); print('CUDA', torch.cuda.is_available())"
if ($LASTEXITCODE -ne 0) { throw "Python dependencies are missing. Run: pip install -r camlds_real_full_arch\requirements.txt" }

Write-Host "[2/5] Verifying frozen CAM-LDS files (CasinoLimit's are verified on every load)..."
python camlds_real_full_arch\spec_d1.py
if ($LASTEXITCODE -ne 0) { throw "Frozen CAM-LDS verification failed. Do not run against changed files." }

Write-Host "[3/5] Running unit tests (both worlds) and the integration smoke test..."
python -m unittest discover -s deception_comparison\adapted\asd_tgxai\tests
if ($LASTEXITCODE -ne 0) { throw "ASD-TGXAI unit tests failed." }
python deception_comparison\adapted\asd_tgxai\run_asd_tgxai.py smoke --world camlds
if ($LASTEXITCODE -ne 0) { throw "ASD-TGXAI smoke test failed." }

Write-Host "[4/5] Training missing cells, CAM-LDS then CasinoLimit (safe to stop with Ctrl+C and resume)..."
foreach ($world in @("camlds", "casinolimit")) {
    python -u deception_comparison\adapted\asd_tgxai\run_asd_tgxai.py run --world $world --device $Device --workers $Workers
    if ($LASTEXITCODE -ne 0) { throw "Training stopped or failed ($world). Completed cells are preserved; rerun this script to resume." }
}

Write-Host "[5/5] Producing the matched comparisons..."
foreach ($world in @("camlds", "casinolimit")) {
    python deception_comparison\adapted\asd_tgxai\run_asd_tgxai.py compare --world $world
    if ($LASTEXITCODE -ne 0) { throw "Comparison generation failed ($world); do not delete completed cells." }
}

Write-Host "FINISHED: deception_comparison\adapted\asd_tgxai\results_v1.2\COMPARISON_camlds.txt and COMPARISON_casinolimit.txt. Push results_v1.2 (model.pt files stay local)."
