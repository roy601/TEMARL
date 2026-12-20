& {
    $ErrorActionPreference = "Stop"
    $repo = "C:\Users\CMR\TEMARL"
    $backupBase = "C:\Users\CMR\TEMARL_backups"
    $stamp = Get-Date -Format "yyyyMMdd_HHmmss_fff"
    $v2 = "EEMARL v2 pilot (exploratory)"
    $v1 = "EEMARL v.1"
    if (!(Test-Path -LiteralPath (Join-Path $repo '.git'))) { throw 'TEMARL repository missing.' }

    function Git-Checked([string]$At, [string[]]$Arguments) {
        & git -C $At @Arguments
        if ($LASTEXITCODE -ne 0) { throw "Git stopped: $($Arguments -join ' '). Original files are safe." }
    }
    function Hash-File([string]$Path) {
        (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
    }
    function Write-Json([string]$Path, $Value) {
        [IO.File]::WriteAllText($Path, ($Value | ConvertTo-Json -Depth 10), [Text.UTF8Encoding]::new($false))
    }
    $active = @(Get-CimInstance Win32_Process | Where-Object {
        $_.Name -match '^python(w)?\.exe$' -and
        $_.CommandLine -match '(run_(exploration|critic|goal_loss|heuristic|eemarl)\.py|pilot\.py).*\b(run|rl|encoders|smoke|counterfactual)\b'
    })
    if ($active.Count) { throw 'Training/evaluation is active. Finish or stop it before exporting.' }
    Git-Checked $repo @('lfs','version')
    Git-Checked $repo @('fetch','origin','main')
    $pub = Join-Path $env:USERPROFILE "TEMARL_publish\ALL_TESTS_$stamp"
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $pub) | Out-Null
    Git-Checked $repo @('worktree','add','-b',"pc2-all-tests-$stamp",$pub,'origin/main')
    Write-Host "Publishing workspace: $pub" -ForegroundColor Yellow
    Git-Checked $pub @('lfs','install','--local')
    [IO.File]::AppendAllText((Join-Path $pub '.gitattributes'), "`n/PC2_RESTORED_TESTS/** -text`n", [Text.UTF8Encoding]::new($false))
    Git-Checked $pub @('lfs','track','PC2_RESTORED_TESTS/**/*.pt','PC2_RESTORED_TESTS/**/*.pth','PC2_RESTORED_TESTS/**/*.ckpt','PC2_RESTORED_TESTS/**/*.pkl','PC2_RESTORED_TESTS/**/*.bin','PC2_RESTORED_TESTS/**/*.bundle')
    Git-Checked $pub @('add','--','.gitattributes')
    Git-Checked $pub @('commit','-m','Configure LFS for complete PC2 test snapshots')

    $sources = @()
    if (Test-Path -LiteralPath $backupBase) {
        foreach ($b in Get-ChildItem -LiteralPath $backupBase -Directory | Where-Object { $_.Name -match '^(PC2_|BEFORE_GOAL_LOSS_)' } | Sort-Object Name) {
            $sources += @{Name=$b.Name; Root=$b.FullName}
        }
    }
    $sources += @{Name="CURRENT_PC2_$stamp"; Root=$repo}
    $commits = 0
    $missingTotal = 0

    foreach ($source in $sources) {
        $groups = @()
        $sourceV2 = Join-Path $source.Root $v2
        if (Test-Path -LiteralPath $sourceV2) {
            $groups += @{Name='shared_v2_documents'; Relative=$v2; Mode='top'}
            foreach ($d in Get-ChildItem -LiteralPath $sourceV2 -Directory) {
                if ($d.Name -in @('__pycache__','.git','.venv','venv','node_modules')) { continue }
                $groups += @{Name=$d.Name; Relative="$v2/$($d.Name)"; Mode='tree'}
            }
        }
        if (Test-Path -LiteralPath (Join-Path $source.Root $v1)) {
            $groups += @{Name='shared_v1_code_configs_tests'; Relative=$v1; Mode='source'}
            foreach ($d in Get-ChildItem -LiteralPath (Join-Path $source.Root $v1) -Directory | Where-Object { $_.Name -like 'results*' }) {
                $groups += @{Name="v1_$($d.Name)"; Relative="$v1/$($d.Name)"; Mode='tree'}
            }
        }


        foreach ($group in $groups) {
            $from = Join-Path $source.Root $group.Relative
            $relative = "PC2_RESTORED_TESTS/$($source.Name)/$($group.Name)"
            $export = Join-Path $pub $relative
            $payload = Join-Path $export 'files'
            $to = Join-Path $payload $group.Relative
            New-Item -ItemType Directory -Force -Path $to | Out-Null
            Write-Host "`nExporting $($source.Name)/$($group.Name)" -ForegroundColor Cyan

            if ($group.Mode -eq 'tree') {
                & robocopy.exe $from $to /E /COPY:DAT /DCOPY:DAT /XJ /R:2 /W:1 /NP /NFL /NDL /XF *.lock *.tmp sealed* /XD .git .venv venv node_modules __pycache__ heartbeat sealed
                if ($LASTEXITCODE -ge 8) { throw "Copy failed: $from" }
            } else {
                $files = if ($group.Mode -eq 'top') {
                    @(Get-ChildItem -LiteralPath $from -File -Force)
                } else {
                    @(Get-ChildItem -LiteralPath $from -Recurse -File -Force | Where-Object {
                        $tail = $_.FullName.Substring($from.Length + 1)
                        $tail -notmatch '(^|[\\/])(results[^\\/]*|out[^\\/]*|data|datasets|\.git|\.venv|venv|node_modules|__pycache__)([\\/]|$)' -and
                        ($_.Extension -in @('.py','.ps1','.sh','.bat','.cmd','.md','.txt','.json','.yaml','.yml','.toml','.ini','.cfg','.csv','.xml','.ipynb') -or $_.Name -in @('.gitignore','.gitattributes'))
                    })
                }
                foreach ($f in $files) {
                    $target = Join-Path $to ($f.FullName.Substring($from.Length + 1))
                    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $target) | Out-Null
                    Copy-Item -LiteralPath $f.FullName -Destination $target
                }
            }

            $missingWeights = @()
            $recoveredWeights = @()
            foreach ($record in Get-ChildItem -LiteralPath $payload -Recurse -File -Filter 'result.json') {
                $r = Get-Content -LiteralPath $record.FullName -Raw | ConvertFrom-Json
                if ($r.PSObject.Properties.Name -contains 'actor_pt_sha256') {
                    $actor = Join-Path $record.DirectoryName 'actor.pt'
                    $actorRelative = $actor.Substring($payload.Length + 1)
                    if (!(Test-Path -LiteralPath $actor)) {
                        foreach ($candidateSource in $sources) {
                            $candidate = Join-Path $candidateSource.Root $actorRelative
                            if ((Test-Path -LiteralPath $candidate) -and (Hash-File $candidate) -eq $r.actor_pt_sha256) {
                                Copy-Item -LiteralPath $candidate -Destination $actor
                                $recoveredWeights += "$actorRelative from $($candidateSource.Name)"
                                break
                            }
                        }
                    }
                    if (!(Test-Path -LiteralPath $actor)) {
                        $missingWeights += $actorRelative
                        continue
                    }
                    if ((Hash-File $actor) -ne $r.actor_pt_sha256) { throw "Actor hash mismatch: $actor" }
                }
            }
            foreach ($record in Get-ChildItem -LiteralPath $payload -Recurse -File -Filter 'encoder_record.json') {
                $r = Get-Content -LiteralPath $record.FullName -Raw | ConvertFrom-Json
                $modelRelative = "$v1/" + $r.checkpoint
                $model = Join-Path $payload $modelRelative
                if (!(Test-Path -LiteralPath $model)) {
                    foreach ($candidateSource in $sources) {
                        $candidate = Join-Path $candidateSource.Root $modelRelative
                        if ((Test-Path -LiteralPath $candidate) -and (Hash-File $candidate) -eq $r.checkpoint_sha256) {
                            New-Item -ItemType Directory -Force -Path (Split-Path -Parent $model) | Out-Null
                            Copy-Item -LiteralPath $candidate -Destination $model
                            $recoveredWeights += "$modelRelative from $($candidateSource.Name)"
                            break
                        }
                    }
                    if (!(Test-Path -LiteralPath $model)) {
                        $missingWeights += $modelRelative
                        continue
                    }
                }
                if ((Hash-File $model) -ne $r.checkpoint_sha256) { throw "Encoder hash mismatch: $modelRelative" }
            }

            $inventory = @()
            foreach ($f in Get-ChildItem -LiteralPath $payload -Recurse -File) {
                if ($f.Length -ge 100MB -and $f.Extension -notin @('.pt','.pth','.ckpt','.pkl','.bin','.bundle')) {
                    $largePath = $f.FullName.Substring($pub.Length + 1).Replace('\','/')
                    Git-Checked $pub @('lfs','track','--filename',$largePath)
                }
                $inventory += [pscustomobject]@{
                    Path=$f.FullName.Substring($payload.Length + 1).Replace('\','/')
                    Bytes=$f.Length
                    SHA256=(Hash-File $f.FullName)
                }
            }
            if (!$inventory.Count) { continue }
            $snapshotHasSource = @(Get-ChildItem -LiteralPath $sourceV2 -Recurse -File -Filter '*.py' -ErrorAction SilentlyContinue).Count -gt 0
            Write-Json (Join-Path $export 'MANIFEST.json') ([pscustomobject]@{
                Snapshot=$source.Name
                Group=$group.Name
                SourcePolicy='Code only from this snapshot; absent weights recovered from another snapshot only on an exact recorded hash match.'
                SnapshotContainsV2Source=$snapshotHasSource
                Excluded='Environment packages/caches/locks and sealed outputs are not exported; original backups stay intact.'
                MissingWeights=$missingWeights
                RecoveredWeights=$recoveredWeights
                Files=$inventory
            })
            $missingTotal += $missingWeights.Count
            if ($missingWeights.Count) {
                Write-Host "Weights unavailable: $($missingWeights.Count); listed in MANIFEST.json" -ForegroundColor Yellow
            }
            Git-Checked $pub @('add','--force','--',$relative)
            Git-Checked $pub @('add','--','.gitattributes')
            Git-Checked $pub @('commit','-m',"Archive PC2 $($source.Name): $($group.Name) code configs tests results weights")
            $commits++
        }
    }
    if (!$commits) { throw 'No test files found. Nothing pushed.' }
    # Preserve local/unpublished Git history, separately from the working files.
    $historyRelative = "PC2_RESTORED_TESTS/CURRENT_PC2_$stamp/git_history"
    $historyDir = Join-Path $pub $historyRelative
    New-Item -ItemType Directory -Force -Path $historyDir | Out-Null
    Git-Checked $repo @('bundle','create',(Join-Path $historyDir 'REPOSITORY_HISTORY.bundle'),'HEAD')
    Git-Checked $repo @('bundle','verify',(Join-Path $historyDir 'REPOSITORY_HISTORY.bundle'))
    Write-Json (Join-Path $historyDir 'MANIFEST.json') ([pscustomobject]@{
        Scope='Commits reachable from the original PC2 HEAD, including unpublished commits'
        SHA256=(Hash-File (Join-Path $historyDir 'REPOSITORY_HISTORY.bundle'))
    })
    Git-Checked $pub @('add','--force','--',$historyRelative)
    Git-Checked $pub @('commit','-m','Preserve PC2 local and unpublished Git history')
    $commits++
    Git-Checked $pub @('pull','--no-rebase','--no-edit','--no-ff','origin','main')
    Git-Checked $pub @('push','origin','HEAD:main')
    Write-Host "`nPUSH COMPLETED: $commits separate snapshot/run commits." -ForegroundColor Green
    Write-Host 'GitHub folder: PC2_RESTORED_TESTS/'
    Write-Host "Local publishing workspace: $pub"
    Write-Host "Unavailable weight references: $missingTotal (see manifests)." -ForegroundColor Yellow
    Write-Host 'Original repository and backup folders were preserved.'
}
