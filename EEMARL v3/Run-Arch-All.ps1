# EEMARL v3 encoder study 0.2 (EXPLORATORY): all four runs on ONE computer, one after another, each with every
# worker the threads and the free memory allow (Run-Arch.ps1: threads - 2 cell workers; CasinoLimit starts limited by
# memory). Order: CAM-LDS LSTM, CAM-LDS Transformer, CasinoLimit LSTM, CasinoLimit Transformer. Each run trains,
# opens and writes results\encoder_arch\COMPARE_<dataset>.md. A run that fails is reported and the next one starts;
# run the same command again to finish it (finished work is kept). The computer is kept awake throughout.
# -Device cuda: Stage 4's PPO update on the GPU (Run-Arch.ps1 -Device cuda; results in ..._arch_<arch>_gpu).
# -WithGru (with -Device cuda): after the four, the confirmation's own GRU with the GPU update (what the device alone
# changes; CAM-LDS and CasinoLimit).
#   .\Run-Arch-All.ps1                 (about 21 hours on PC 1 with the CPU only: CAM-LDS ~5 h per encoder, CasinoLimit ~6 h)
#   .\Run-Arch-All.ps1 -Device cuda    (the same four runs, PPO update on the GPU: about 10-12 hours if the probe's
#                                       speed-up holds; each run prints the probe's figure first)
#   .\Run-Arch-All.ps1 -Device cuda -WithGru    (+ about 3-4 hours: the GRU runs reuse the confirmation's starts)
#   .\Run-Arch-All.ps1 -Only camlds    (only the CAM-LDS runs)
[CmdletBinding()]
param([ValidateSet("", "camlds", "casinolimit")][string]$Only = "", [ValidateSet("cpu", "cuda")][string]$Device = "cpu",
      [switch]$WithGru, [int]$Workers = 0, [string]$Python = "")
$ErrorActionPreference = "Stop"
$Here = $PSScriptRoot
if ($WithGru -and $Device -ne "cuda") { throw "-WithGru needs -Device cuda (the GRU's CPU run is the confirmation itself)" }
$Suffix = if ($Device -eq "cuda") { "_gpu" } else { "" }
$All = @("camlds:lstm", "camlds:transformer", "casinolimit:lstm", "casinolimit:transformer")
if ($WithGru) { $All += @("camlds:gru", "casinolimit:gru") }
$Runs = New-Object System.Collections.Generic.List[string]
foreach ($r in $All) {
    if (-not $Only -or $r.StartsWith("${Only}:")) { $Runs.Add($r) }
}
Add-Type -Namespace V3AA -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);'
$t0 = Get-Date
$done = New-Object System.Collections.Generic.List[string]
$failed = New-Object System.Collections.Generic.List[string]
try {
    foreach ($r in $Runs) {
        $ds, $arch = $r.Split(":")
        [void][V3AA.Power]::SetThreadExecutionState([uint32]"0x80000001")    # awake between runs too
        Write-Host ("===== encoder study: {0} {1}, update on {2} (started {3:HH:mm}) =====" -f $arch, $ds, $Device, (Get-Date))
        $p = @{ Dataset = $ds; Arch = $arch; Device = $Device }
        if ($Workers -gt 0) { $p.Workers = $Workers }
        if ($Python) { $p.Python = $Python }
        try {
            & (Join-Path $Here "Run-Arch.ps1") @p
            $done.Add("$arch $ds")
        }
        catch {
            Write-Warning "$arch $ds stopped: $_"
            $failed.Add("$arch $ds")
        }
    }
}
finally {
    [void][V3AA.Power]::SetThreadExecutionState([uint32]"0x80000000")
}
$stopped = if ($failed.Count) { $failed -join ", " } else { "none" }
Write-Host ("ALL RUNS FINISHED in {0:N1} h. Done: {1}. Stopped: {2}." -f ((Get-Date) - $t0).TotalHours, ($done -join ", "), $stopped)
$paths = @("`"EEMARL v3/results/encoder_arch`"")
foreach ($r in $Runs) {
    $ds, $arch = $r.Split(":")
    if (Test-Path (Join-Path $Here "results\confirm_${ds}_arch_$arch$Suffix")) { $paths += "`"EEMARL v3/results/confirm_${ds}_arch_$arch$Suffix`"" }
}
Write-Host "Commit: git add $($paths -join ' '); git commit -m `"EEMARL v3 encoder study: results`"; git pull --no-rebase --no-edit; git push"
