<#
.SYNOPSIS
    Synchronizes curated Backend-Master sub-skills with the GitHub repository
    and optionally deploys the self-contained skill package locally.

.PARAMETER DryRun
    Simulates changes without modifying the Git repository.

.PARAMETER AutoPush
    Automatically commits and pushes changes to GitHub if changes exist.

.PARAMETER DeployLocal
    Mirrors the full self-contained backend-master package (SKILL.md, REFERENCES.md,
    commands/, scripts/, skills/) into ~/.gemini/config/skills/backend-master and
    ~/.agents/skills/backend-master.

.PARAMETER CommitMessage
    Custom commit message. If omitted, an informative summary is generated.
#>
param(
    [switch]$DryRun,
    [switch]$AutoPush = $true,
    [switch]$DeployLocal,
    [string]$CommitMessage = ""
)

$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Split-Path -Parent $scriptDir
$skillsTargetDir = Join-Path $repoRoot "skills"
$lockFile = Join-Path $repoRoot "upstream-lock.json"
$localSkillsBase = Join-Path $HOME (Join-Path ".agents" "skills")

if (-not (Test-Path $lockFile)) {
    throw "upstream-lock.json not found at: $lockFile"
}

$lockData = Get-Content $lockFile -Raw | ConvertFrom-Json
$backendSkills = @()
foreach ($prop in $lockData.sources.PSObject.Properties) {
    $backendSkills += $prop.Value.skills
}
$backendSkills = $backendSkills | Sort-Object -Unique

function Invoke-MirrorDirectory([string]$src, [string]$dst, [string[]]$excludeDirs = @(), [string[]]$excludeFiles = @()) {
    if (Get-Command "robocopy.exe" -ErrorAction SilentlyContinue) {
        $rArgs = @($src, $dst, "/MIR")
        if ($excludeDirs.Count -gt 0) { $rArgs += @("/XD") + $excludeDirs }
        if ($excludeFiles.Count -gt 0) { $rArgs += @("/XF") + $excludeFiles }
        $rArgs += @("/NFL", "/NDL", "/NJH", "/NJS", "/nc", "/ns", "/np")
        & robocopy.exe @rArgs | Out-Null
        if ($LASTEXITCODE -ge 8) {
            throw "robocopy failed with exit code $LASTEXITCODE mirroring '$src' -> '$dst'"
        }
        $global:LASTEXITCODE = 0
    } else {
        if (-not (Test-Path $dst)) {
            New-Item -ItemType Directory -Path $dst -Force | Out-Null
        }
        Get-ChildItem -Path $src -Recurse | ForEach-Object {
            $rel = [System.IO.Path]::GetRelativePath($src, $_.FullName)
            $destPath = Join-Path $dst $rel
            $skip = $false
            foreach ($exDir in $excludeDirs) {
                if ($rel -split "[\\/]" -contains $exDir) { $skip = $true; break }
            }
            foreach ($exFile in $excludeFiles) {
                if ($_.Name -eq $exFile) { $skip = $true; break }
            }
            if (-not $skip) {
                if ($_.PSIsContainer) {
                    if (-not (Test-Path $destPath)) { New-Item -ItemType Directory -Path $destPath -Force | Out-Null }
                } else {
                    $parent = Split-Path $destPath -Parent
                    if (-not (Test-Path $parent)) { New-Item -ItemType Directory -Path $parent -Force | Out-Null }
                    Copy-Item -Path $_.FullName -Destination $destPath -Force
                }
            }
        }
        if (Test-Path $dst) {
            Get-ChildItem -Path $dst -Recurse | ForEach-Object {
                $rel = [System.IO.Path]::GetRelativePath($dst, $_.FullName)
                $srcPath = Join-Path $src $rel
                if (-not (Test-Path $srcPath)) {
                    Remove-Item -Path $_.FullName -Recurse -Force -ErrorAction SilentlyContinue
                }
            }
        }
    }
}

function Deploy-LocalPackage([string]$targetRoot) {
    Write-Host "Deploying self-contained package to: $targetRoot" -ForegroundColor Cyan
    if (-not (Test-Path $targetRoot)) {
        New-Item -ItemType Directory -Path $targetRoot -Force | Out-Null
    }
    foreach ($file in @("SKILL.md", "REFERENCES.md", "README.md", "upstream-lock.json")) {
        $srcFile = Join-Path $repoRoot $file
        if (Test-Path $srcFile) {
            Copy-Item -Path $srcFile -Destination (Join-Path $targetRoot $file) -Force
        }
    }
    foreach ($dir in @("commands", "scripts", "skills")) {
        $srcDir = Join-Path $repoRoot $dir
        $dstDir = Join-Path $targetRoot $dir
        if (Test-Path $srcDir) {
            Invoke-MirrorDirectory $srcDir $dstDir @(".git", "node_modules", "__pycache__") @(".DS_Store", "desktop.ini", "Thumbs.db")
        }
    }
}

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  Backend-Master Skill Synchronizer" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "Local source:  $localSkillsBase"
Write-Host "Repo target:   $skillsTargetDir"
Write-Host "Total Managed Sub-Skills: $($backendSkills.Count)"
Write-Host "DryRun Mode:   $DryRun"
Write-Host "DeployLocal:   $DeployLocal"
Write-Host ""

if ($DeployLocal) {
    $deployTargets = @(
        (Join-Path $HOME (Join-Path ".gemini" (Join-Path "config" (Join-Path "skills" "backend-master")))),
        (Join-Path $HOME (Join-Path ".agents" (Join-Path "skills" "backend-master")))
    )
    foreach ($target in $deployTargets) {
        if ($DryRun) {
            Write-Host "  [DEPLOY-DRYRUN] Would mirror package to: $target" -ForegroundColor Yellow
        } else {
            Deploy-LocalPackage $target
        }
    }
    Write-Host "Local deployment complete." -ForegroundColor Green
    if (-not $AutoPush) {
        return
    }
}

if (-not (Test-Path $skillsTargetDir)) {
    if (-not $DryRun) {
        New-Item -ItemType Directory -Path $skillsTargetDir -Force | Out-Null
    }
}

$copiedCount = 0
$prunedCount = 0

foreach ($skill in $backendSkills) {
    $srcSkillPath = Join-Path $localSkillsBase $skill
    $dstSkillPath = Join-Path $skillsTargetDir $skill

    if (Test-Path $srcSkillPath) {
        if ($DryRun) {
            Write-Host "  [SYNC] Would copy/update skill: $skill" -ForegroundColor Yellow
        } else {
            Invoke-MirrorDirectory $srcSkillPath $dstSkillPath @(".git", "node_modules", "__pycache__") @(".DS_Store", "desktop.ini", "Thumbs.db")
        }
        $copiedCount++
    } elseif (Test-Path $dstSkillPath) {
        Write-Host "  [KEEP] Repo skill present locally only in repo: $skill" -ForegroundColor DarkGray
    }
}

if (Test-Path $skillsTargetDir) {
    $existingInRepo = Get-ChildItem -Directory $skillsTargetDir | Select-Object -ExpandProperty Name
    foreach ($repoSkill in $existingInRepo) {
        if ($backendSkills -notcontains $repoSkill) {
            $toRemove = Join-Path $skillsTargetDir $repoSkill
            if ($DryRun) {
                Write-Host "  [PRUNE-UNTRACKED] Would delete: $repoSkill" -ForegroundColor Red
            } else {
                Write-Host "  [PRUNE-UNTRACKED] Deleting untracked: $repoSkill" -ForegroundColor Red
                Remove-Item -Path $toRemove -Recurse -Force
            }
            $prunedCount++
        }
    }
}

Write-Host ""
Write-Host "Sync scan completed. Synced from local: $copiedCount | Pruned: $prunedCount" -ForegroundColor Green

if ($DryRun) {
    Write-Host "Dry run completed. No files were committed or pushed." -ForegroundColor Cyan
    return
}

Set-Location $repoRoot
$status = git status --porcelain

if ([string]::IsNullOrWhiteSpace($status)) {
    Write-Host "No changes detected. Repository is fully up-to-date." -ForegroundColor Green
    return
}

Write-Host "Changes detected in repository:" -ForegroundColor Yellow
git status -s

if ($AutoPush) {
    git add -A
    if ([string]::IsNullOrWhiteSpace($CommitMessage)) {
        $timestamp = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
        $CommitMessage = "sync: backend-master sub-skills ($timestamp)"
    }

    git commit -m $CommitMessage
    Write-Host "Pushing changes to origin/main..." -ForegroundColor Cyan
    git push origin main
    Write-Host "Successfully pushed changes to GitHub!" -ForegroundColor Green
}
