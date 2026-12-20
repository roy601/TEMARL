& {
    $ErrorActionPreference = "Stop"
    $repo = "C:\Users\CMR\TEMARL"
    $backupBase = "C:\Users\CMR\TEMARL_backups"
    $stamp = Get-Date -Format "yyyyMMdd_HHmmss_fff"
    $v2 = "EEMARL v2 pilot (exploratory)"
    $v1 = "EEMARL v.1"
    $attributesChanged = $false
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
    $weightHashes = @{}
    $resolvedWeights = @{}
    $script:weightFiles = $null
    function Candidate-Hash([string]$Path) {
        try {
            $f = Get-Item -LiteralPath $Path -ErrorAction Stop
            $key = "$($f.FullName)|$($f.Length)|$($f.LastWriteTimeUtc.Ticks)"
            if (!$weightHashes.ContainsKey($key)) { $weightHashes[$key] = Hash-File $f.FullName }
            return $weightHashes[$key]
        } catch { return $null }
    }
    function Recover-Weight([string]$Kind, [string]$Relative, [string]$Expected, [string]$Payload, [string]$Export) {
        $Expected = $Expected.ToLowerInvariant()
        if ($Expected -notmatch '^[0-9a-f]{64}$') { throw "Invalid recorded hash: $Relative" }
        $target = [IO.Path]::GetFullPath((Join-Path $Payload $Relative))
        $allowed = [IO.Path]::GetFullPath($Payload).TrimEnd('\','/') + [IO.Path]::DirectorySeparatorChar
        if (!$target.StartsWith($allowed,[StringComparison]::OrdinalIgnoreCase)) { throw "Checkpoint path escapes export: $Relative" }
        $conflict = $modelClaims.ContainsKey($Relative) -and $modelClaims[$Relative] -ne $Expected
        if (!$modelClaims.ContainsKey($Relative)) { $modelClaims[$Relative] = $Expected }
        $actual = if (Test-Path -LiteralPath $target) { Hash-File $target } else { $null }
        if ($actual -eq $Expected) {
            return [pscustomobject]@{Status='matched'; Kind=$Kind; Path=$Relative; ExpectedSHA256=$Expected; File=$target.Substring($Export.Length+1); PathConflict=$conflict; PreservedMismatch=$null}
        }
        $preserved = $null
        if ($actual -and !$conflict) {
            $q = Join-Path $Export ("UNMATCHED/"+$actual+'.pt')
            New-Item -ItemType Directory -Force -Path (Split-Path -Parent $q) | Out-Null
            Copy-Item -LiteralPath $target -Destination $q -Force
            if ((Hash-File $q) -ne $actual) { throw "Could not preserve mismatched bytes: $Relative" }
            $preserved = [pscustomobject]@{File=$q.Substring($Export.Length+1); ActualSHA256=$actual; ExpectedSHA256=$Expected}
        }
        $found = $null
        if ($resolvedWeights.ContainsKey($Expected) -and (Candidate-Hash $resolvedWeights[$Expected]) -eq $Expected) {
            $found = $resolvedWeights[$Expected]
        }
        if (!$found) {
            foreach ($src in $sources) {
                $candidate = Join-Path $src.Root $Relative
                if ((Test-Path -LiteralPath $candidate) -and (Candidate-Hash $candidate) -eq $Expected) { $found=$candidate; break }
            }
        }
        if (!$found -and $lfsObjectRoot) {
            $cachedObject = Join-Path $lfsObjectRoot ($Expected.Substring(0,2)+'/'+$Expected.Substring(2,2)+'/'+$Expected)
            if ((Test-Path -LiteralPath $cachedObject) -and (Candidate-Hash $cachedObject) -eq $Expected) { $found=$cachedObject }
        }
        if (!$found) {
            if ($null -eq $script:weightFiles) {
                Write-Host 'Searching available EEMARL model files by hash; paths/names may differ...' -ForegroundColor Cyan
                $roots = @($sources | ForEach-Object {
                    Get-ChildItem -LiteralPath $_.Root -Directory -ErrorAction SilentlyContinue |
                        Where-Object { $_.Name -like 'EEMARL*' } | Select-Object -ExpandProperty FullName
                })
                foreach ($base in @((Join-Path $env:USERPROFILE 'TP'),(Join-Path $env:USERPROFILE 'TEMARL_publish'))) {
                    if (Test-Path -LiteralPath $base) {
                        $roots += @(Get-ChildItem -LiteralPath $base -Directory -ErrorAction SilentlyContinue |
                            Where-Object { $_.FullName -ne $pub } | Select-Object -ExpandProperty FullName)
                    }
                }
                $script:weightFiles = @($roots | Select-Object -Unique | ForEach-Object {
                    Get-ChildItem -LiteralPath $_ -Recurse -File -ErrorAction SilentlyContinue |
                        Where-Object { $_.Extension -in @('.pt','.pth','.ckpt','.bin') }
                } | Sort-Object FullName -Unique)
            }
            foreach ($f in $script:weightFiles) {
                if ((Candidate-Hash $f.FullName) -eq $Expected) { $found=$f.FullName; break }
            }
        }
        if ($found) {
            $resolvedWeights[$Expected] = $found
            $recovery = Join-Path $Export ("RECOVERED_WEIGHTS/"+$Expected+'.pt')
            New-Item -ItemType Directory -Force -Path (Split-Path -Parent $recovery) | Out-Null
            Copy-Item -LiteralPath $found -Destination $recovery -Force
            if ((Hash-File $recovery) -ne $Expected) { throw "Recovered weight failed verification: $Relative" }
            if (!$conflict) {
                New-Item -ItemType Directory -Force -Path (Split-Path -Parent $target) | Out-Null
                Copy-Item -LiteralPath $recovery -Destination $target -Force
                if ((Hash-File $target) -ne $Expected) { throw "Export replacement failed: $Relative" }
            }
            Write-Host "RECOVERED $Kind : $Relative" -ForegroundColor Green
            return [pscustomobject]@{Status='recovered'; Kind=$Kind; Path=$Relative; ExpectedSHA256=$Expected; Source=$found; File=$recovery.Substring($Export.Length+1); PathConflict=$conflict; PreservedMismatch=$preserved}
        }
        Write-Host "NO MATCH $Kind : $Relative; original bytes preserved, marked unresolved" -ForegroundColor Yellow
        return [pscustomobject]@{Status='missing'; Kind=$Kind; Path=$Relative; ExpectedSHA256=$Expected; ObservedSHA256=$actual; PathConflict=$conflict; PreservedMismatch=$preserved}
    }
    $active = @(Get-CimInstance Win32_Process | Where-Object {
        $_.Name -match '^python(w)?\.exe$' -and
        $_.CommandLine -match '(run_(exploration|critic|goal_loss|heuristic|eemarl)\.py|pilot\.py).*\b(run|rl|encoders|smoke|counterfactual)\b'
    })
    if ($active.Count) { throw 'Training/evaluation is active. Finish or stop it before exporting.' }
    Git-Checked $repo @('lfs','version')
    $commonGit = & git -C $repo rev-parse --git-common-dir
    if ($LASTEXITCODE -ne 0) { throw 'Could not locate the repository model cache.' }
    if (![IO.Path]::IsPathRooted($commonGit)) { $commonGit = Join-Path $repo $commonGit }
    $lfsObjectRoot = Join-Path $commonGit 'lfs/objects'
    Git-Checked $repo @('fetch','origin','main')
    $pub = Join-Path $env:USERPROFILE "TP\$stamp"
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $pub) | Out-Null
    $oldSmudge = $env:GIT_LFS_SKIP_SMUDGE
    try {
        $env:GIT_LFS_SKIP_SMUDGE = '1'
        Git-Checked $repo @('worktree','add','-b',"pc2-all-tests-$stamp",$pub,'origin/main')
    } finally { $env:GIT_LFS_SKIP_SMUDGE = $oldSmudge }
    Write-Host "Publishing workspace: $pub" -ForegroundColor Yellow
    Git-Checked $pub @('lfs','install','--local')
    $attributes = Join-Path $pub '.gitattributes'
    $existingAttributes = if (Test-Path -LiteralPath $attributes) { [IO.File]::ReadAllText($attributes) } else { '' }
    if ($existingAttributes -notmatch '(?m)^/PC2_RESTORED_TESTS/\*\* -text\r?$') {
        [IO.File]::AppendAllText($attributes, "`n/PC2_RESTORED_TESTS/** -text`n", [Text.UTF8Encoding]::new($false))
    }
    Git-Checked $pub @('lfs','track','PC2_RESTORED_TESTS/**/*.pt','PC2_RESTORED_TESTS/**/*.pth','PC2_RESTORED_TESTS/**/*.ckpt','PC2_RESTORED_TESTS/**/*.pkl','PC2_RESTORED_TESTS/**/*.bin','PC2_RESTORED_TESTS/**/*.bundle')
    Git-Checked $pub @('add','--','.gitattributes')
    & git -C $pub diff --cached --quiet
    if ($LASTEXITCODE -eq 1) {
        Git-Checked $pub @('commit','-m','Configure LFS for complete PC2 test snapshots')
        $attributesChanged = $true
    } elseif ($LASTEXITCODE -ne 0) { throw 'Could not inspect LFS configuration changes.' }
    $indexPath = Join-Path $pub 'PC2_RESTORED_TESTS/EXPORT_INDEX.json'
    $exportIndex = @{}
    if (Test-Path -LiteralPath $indexPath) {
        $savedIndex = Get-Content -LiteralPath $indexPath -Raw | ConvertFrom-Json
        foreach ($entry in $savedIndex.PSObject.Properties) { $exportIndex[$entry.Name] = $entry.Value }
    }

    $sources = @()
    if (Test-Path -LiteralPath $backupBase) {
        foreach ($b in Get-ChildItem -LiteralPath $backupBase -Directory | Sort-Object Name) {
            foreach ($root in @($b.FullName, (Join-Path $b.FullName 'TEMARL'), (Join-Path $b.FullName 'repo'))) {
                if ((Test-Path -LiteralPath (Join-Path $root $v1)) -or (Test-Path -LiteralPath (Join-Path $root $v2))) {
                    $sources += @{Name=$b.Name; Key=$b.Name; Root=$root}
                    break
                }
            }
        }
    }
    $sources += @{Name="CURRENT_PC2_$stamp"; Key="CURRENT_PC2"; Root=$repo}
    $commits = 0
    $missingTotal = 0

    foreach ($source in $sources) {
        $sourceHasher = [Security.Cryptography.SHA256]::Create()
        try {
            $sourceId = 's_' + ([BitConverter]::ToString($sourceHasher.ComputeHash([Text.Encoding]::UTF8.GetBytes($source.Name)))).Replace('-','').Substring(0,10).ToLowerInvariant()
        } finally { $sourceHasher.Dispose() }
        $groups = @(@{Name='root_eemarl_plans'; Relative=''; Mode='root_docs'})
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


        foreach ($extra in Get-ChildItem -LiteralPath $source.Root -Directory | Where-Object { $_.Name -like 'EEMARL*' -and $_.Name -ne $v1 -and $_.Name -ne $v2 }) {
            $groups += @{Name=$extra.Name; Relative=$extra.Name; Mode='tree'}
        }
        foreach ($group in $groups) {
            $from = if ($group.Mode -eq 'root_docs') { $source.Root } else { Join-Path $source.Root $group.Relative }
            $groupId = if ($group.Name -eq 'shared_v1_code_configs_tests') { 'v1_source' }
                elseif ($group.Name -eq 'shared_v2_documents') { 'v2_docs' }
                elseif ($group.Name -eq 'root_eemarl_plans') { 'root_plans' }
                else { $group.Name }
            $relative = "PC2_RESTORED_TESTS/$sourceId/$groupId"
            $export = Join-Path $pub $relative
            if (Test-Path -LiteralPath (Join-Path $export 'MANIFEST.json')) {
                $relative += "/v_$(Get-Date -Format yyMMddHHmmss)"
                $export = Join-Path $pub $relative
            }
            $payload = Join-Path $export 'files'
            $to = if ($group.Mode -eq 'root_docs') { $payload } else { Join-Path $payload $group.Relative }
            New-Item -ItemType Directory -Force -Path $to | Out-Null
            Write-Host "`nExporting $($source.Name)/$($group.Name)" -ForegroundColor Cyan

            if ($group.Mode -eq 'tree') {
                & robocopy.exe $from $to /E /COPY:DAT /DCOPY:DAT /XJ /R:2 /W:1 /NP /NFL /NDL /XF *.lock *.tmp sealed* /XD .git .venv venv node_modules __pycache__ heartbeat sealed
                if ($LASTEXITCODE -ge 8) { throw "Copy failed: $from" }
            } else {
                $files = if ($group.Mode -eq 'root_docs') {
                    @(Get-ChildItem -LiteralPath $from -File -Force | Where-Object {
                        $_.Name -like 'EEMARL*' -and $_.Extension -in @('.md','.py','.ps1','.json','.yaml','.yml','.toml','.txt')
                    })
                } elseif ($group.Mode -eq 'top') {
                    @(Get-ChildItem -LiteralPath $from -File -Force)
                } else {
                    @(Get-ChildItem -LiteralPath $from -Recurse -File -Force | Where-Object {
                        $tail = $_.FullName.Substring($from.Length + 1)
                        $tail -notmatch '(^|[\\/])(results[^\\/]*|out[^\\/]*|data|datasets|\.git|\.venv|venv|node_modules|__pycache__)([\\/]|$)' -and
                        ($_.Extension -in @('.py','.ps1','.sh','.bat','.cmd','.md','.txt','.json','.yaml','.yml','.toml','.ini','.cfg','.csv','.xml','.ipynb','.js','.ts','.tsx','.jsx','.html','.css','.c','.cpp','.h','.hpp','.cu','.sql','.r','.jsonl','.pt','.pth','.ckpt','.pkl','.bin','.npz','.npy') -or $_.Name -in @('.gitignore','.gitattributes'))
                    })
                }
                foreach ($f in $files) {
                    $target = Join-Path $to ($f.FullName.Substring($from.Length + 1))
                    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $target) | Out-Null
                    Copy-Item -LiteralPath $f.FullName -Destination $target
                }
            }

            $weightAudit = @()
            $modelClaims = @{}
            foreach ($record in Get-ChildItem -LiteralPath $payload -Recurse -File -Filter 'result.json') {
                $r = Get-Content -LiteralPath $record.FullName -Raw | ConvertFrom-Json
                if ($r.PSObject.Properties.Name -contains 'actor_pt_sha256') {
                    $actor = Join-Path $record.DirectoryName 'actor.pt'
                    $weightAudit += Recover-Weight 'actor' ($actor.Substring($payload.Length+1)) $r.actor_pt_sha256 $payload $export
                }
            }
            foreach ($record in Get-ChildItem -LiteralPath $payload -Recurse -File -Filter 'encoder_record.json') {
                $r = Get-Content -LiteralPath $record.FullName -Raw | ConvertFrom-Json
                $weightAudit += Recover-Weight 'encoder' ("$v1/"+$r.checkpoint) $r.checkpoint_sha256 $payload $export
            }
            $missingWeights = @($weightAudit | Where-Object Status -eq 'missing')
            $recoveredWeights = @($weightAudit | Where-Object Status -eq 'recovered')

            $inventory = @()
            foreach ($f in Get-ChildItem -LiteralPath $export -Recurse -File | Where-Object { $_.FullName -ne (Join-Path $export 'MANIFEST.json') }) {
                if ($f.Length -ge 100MB -and $f.Extension -notin @('.pt','.pth','.ckpt','.pkl','.bin','.bundle')) {
                    $largePath = $f.FullName.Substring($pub.Length + 1).Replace('\','/')
                    Git-Checked $pub @('lfs','track','--filename',$largePath)
                }
                $inventory += [pscustomobject]@{
                    Path=$f.FullName.Substring($export.Length + 1).Replace('\','/')
                    Bytes=$f.Length
                    SHA256=(Hash-File $f.FullName)
                }
            }
            if (!$inventory.Count) { continue }
            $inventory = @($inventory | Sort-Object Path)
            $fingerprintText = $inventory | ConvertTo-Json -Depth 6 -Compress
            $hasher = [Security.Cryptography.SHA256]::Create()
            try {
                $fingerprint = ([BitConverter]::ToString($hasher.ComputeHash([Text.Encoding]::UTF8.GetBytes($fingerprintText)))).Replace('-','').ToLowerInvariant()
            } finally { $hasher.Dispose() }
            $indexKey = "$($source.Key)/$($group.Name)"
            if ($exportIndex.ContainsKey($indexKey) -and $exportIndex[$indexKey].Fingerprint -eq $fingerprint) {
                $priorManifest = Join-Path $pub ($exportIndex[$indexKey].ArchivePath + '/MANIFEST.json')
                if (Test-Path -LiteralPath $priorManifest) {
                    $prior = Get-Content -LiteralPath $priorManifest -Raw | ConvertFrom-Json
                    if ($prior.ContentFingerprint -eq $fingerprint) {
                        $missingTotal += [int]$exportIndex[$indexKey].MissingWeightCount
                        Write-Host "SKIP unchanged: $indexKey" -ForegroundColor Green
                        continue
                    }
                }
            }
            $snapshotHasSource = @(Get-ChildItem -LiteralPath $sourceV2 -Recurse -File -Filter '*.py' -ErrorAction SilentlyContinue).Count -gt 0
            Write-Json (Join-Path $export 'MANIFEST.json') ([pscustomobject]@{
                Snapshot=$source.Name
                Group=$group.Name
                SourcePolicy='Code from this snapshot. Missing/mismatched models repaired only in export copies on exact recorded hash match. Original mismatched bytes preserved in UNMATCHED.'
                SnapshotContainsV2Source=$snapshotHasSource
                Excluded='Environment packages/caches/locks and sealed outputs are not exported; original backups stay intact.'
                MissingWeights=$missingWeights
                RecoveredWeights=$recoveredWeights
                WeightAudit=$weightAudit
                AllExpectedWeightBytesAvailable=($missingWeights.Count -eq 0)
                ContentFingerprint=$fingerprint
                Files=$inventory
            })
            $missingTotal += $missingWeights.Count
            if ($missingWeights.Count) {
                Write-Host "Weights unavailable: $($missingWeights.Count); listed in MANIFEST.json" -ForegroundColor Yellow
            }
            Git-Checked $pub @('add','--force','--',$relative)
            Git-Checked $pub @('add','--','.gitattributes')
            $exportIndex[$indexKey] = [pscustomobject]@{Fingerprint=$fingerprint; ArchivePath=$relative; MissingWeightCount=$missingWeights.Count}
            Write-Json $indexPath $exportIndex
            Git-Checked $pub @('add','--force','--','PC2_RESTORED_TESTS/EXPORT_INDEX.json')
            Git-Checked $pub @('commit','-m',"Archive PC2 $($source.Name): $($group.Name) code configs tests results weights")
            $commits++
        }
    }
    if (!$commits -and !$attributesChanged) {
        Write-Host 'No new or changed test files. Existing archives are up to date.' -ForegroundColor Green
        Write-Host "Publishing workspace: $pub"
        return
    }
    # Preserve local/unpublished Git history, separately from the working files.
    $historyRelative = "PC2_RESTORED_TESTS/$sourceId/git_history"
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
