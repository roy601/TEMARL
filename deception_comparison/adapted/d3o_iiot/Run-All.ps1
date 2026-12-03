$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..\..\..")).Path
Set-Location -LiteralPath $root

python -m unittest discover -s deception_comparison/adapted/d3o_iiot/tests
if ($LASTEXITCODE -ne 0) { throw "D3O tests failed" }

python deception_comparison/adapted/d3o_iiot/run_d3o.py smoke
if ($LASTEXITCODE -ne 0) { throw "D3O smoke test failed" }

python deception_comparison/adapted/d3o_iiot/run_d3o.py run --device cuda --workers 4
if ($LASTEXITCODE -ne 0) { throw "D3O full run stopped; rerun this script to resume completed cells" }

python deception_comparison/adapted/d3o_iiot/run_d3o.py compare
if ($LASTEXITCODE -ne 0) { throw "D3O comparison failed" }

Write-Host "D3O-IIoT adapted CAM-LDS run and comparison completed."
