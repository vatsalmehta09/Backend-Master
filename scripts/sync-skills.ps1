<#
.SYNOPSIS
    Synchronizes curated Backend-Master sub-skills with the GitHub repository
    and optionally deploys the self-contained skill package locally.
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

. (Join-Path $scriptDir "mirror.ps1")

if (-not (Test-Path $lockFile)) { throw "upstream-lock.json not found at: $lockFile" }

$lockData = Get-Content $lockFile -Raw | ConvertFrom-Json
$backendSkills = @($lockData.sources.PSObject.Properties | ForEach-Object { $_.Value.skills }) | Sort-Object -Unique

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
    $py = if (Get-Command python -ErrorAction SilentlyContinue) { "python" } else { "python3" }
    $deployArgs = @((Join-Path $scriptDir "deploy_local.py"))
    if ($DryRun) { $deployArgs += "--dry-run" }
    & $py @deployArgs
    if ($LASTEXITCODE -ne 0) { throw "deploy_local.py failed with exit code $LASTEXITCODE" }
    if (-not $AutoPush) { return }
}

if (-not (Test-Path $skillsTargetDir) -and -not $DryRun) {
    New-Item -ItemType Directory -Path $skillsTargetDir -Force | Out-Null
}

$copiedCount = 0
$prunedCount = 0

foreach ($skill in $backendSkills) {
    $srcSkillPath = Join-Path $localSkillsBase $skill
    $dstSkillPath = Join-Path $skillsTargetDir $skill

    if (Test-Path $srcSkillPath) {
        if ($DryRun) { Write-Host "  [SYNC] Would copy/update skill: $skill" -ForegroundColor Yellow }
        else { Invoke-MirrorDirectory $srcSkillPath $dstSkillPath @(".git", "node_modules", "__pycache__") @(".DS_Store", "desktop.ini", "Thumbs.db") }
        $copiedCount++
    } elseif (Test-Path $dstSkillPath) {
        Write-Host "  [KEEP] Repo skill present only in repo: $skill" -ForegroundColor DarkGray
    }
}

if (Test-Path $skillsTargetDir) {
    foreach ($repoSkill in (Get-ChildItem -Directory $skillsTargetDir | Select-Object -ExpandProperty Name)) {
        if ($backendSkills -notcontains $repoSkill) {
            $toRemove = Join-Path $skillsTargetDir $repoSkill
            if ($DryRun) { Write-Host "  [PRUNE-UNTRACKED] Would delete: $repoSkill" -ForegroundColor Red }
            else {
                Write-Host "  [PRUNE-UNTRACKED] Deleting untracked: $repoSkill" -ForegroundColor Red
                Remove-Item -Path $toRemove -Recurse -Force
            }
            $prunedCount++
        }
    }
}

Write-Host ""
Write-Host "Sync scan completed. Synced from local: $copiedCount | Pruned: $prunedCount" -ForegroundColor Green
if ($DryRun) { return }

Set-Location $repoRoot
$status = git status --porcelain
if ([string]::IsNullOrWhiteSpace($status)) {
    Write-Host "No changes detected. Repository is fully up-to-date." -ForegroundColor Green
    return
}

if ($AutoPush) {
    git add -A
    if ([string]::IsNullOrWhiteSpace($CommitMessage)) {
        $CommitMessage = "sync: backend-master sub-skills ($((Get-Date).ToString('yyyy-MM-dd HH:mm:ss')))"
    }
    git commit -m $CommitMessage
    git push origin main
}
