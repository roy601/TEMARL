$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
Set-Location -LiteralPath $root

python -m unittest discover -s deception_comparison/adapted/d3o_iiot/tests
if ($LASTEXITCODE -ne 0) { throw "D3O tests failed" }

foreach ($world in @("camlds", "casinolimit")) {
    python deception_comparison/adapted/d3o_iiot/run_d3o.py run --world $world --device cuda --workers 4
    if ($LASTEXITCODE -ne 0) { throw "D3O $world run stopped; rerun this script to resume completed cells" }
}
foreach ($world in @("camlds", "casinolimit")) {
    python deception_comparison/adapted/d3o_iiot/run_d3o.py compare --world $world
    if ($LASTEXITCODE -ne 0) { throw "D3O $world comparison failed" }
}

Write-Host "D3O-IIoT adapted v1.1: both worlds run and compared. Push results_v1.1/ (model.pt files stay local)."
