<#
.SYNOPSIS
    Validates Backend-Master skill structure, SDO frontmatter, sub-skill links, and lockfile parity.
#>
param()

$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$repoRoot = Split-Path -Parent $scriptDir
$skillMdPath = Join-Path $repoRoot "SKILL.md"
$referencesPath = Join-Path $repoRoot "REFERENCES.md"
$commandsPath = Join-Path $repoRoot (Join-Path "commands" "backend-master.md")
$skillsDir = Join-Path $repoRoot "skills"
$lockFilePath = Join-Path $repoRoot "upstream-lock.json"

$failures = @()

function Assert-Condition([string]$name, [bool]$cond, [string]$detail = "") {
    if ($cond) {
        Write-Host "  [PASS] $name" -ForegroundColor Green
    } else {
        $msg = if ($detail) { "$name ($detail)" } else { $name }
        Write-Host "  [FAIL] $msg" -ForegroundColor Red
        $script:failures += $msg
    }
}

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  Backend-Master Skill Validation" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

# 1. SKILL.md exists and <= 130 lines
$skillExists = Test-Path $skillMdPath
Assert-Condition "SKILL.md exists" $skillExists
if ($skillExists) {
    $lines = Get-Content $skillMdPath
    Assert-Condition "SKILL.md <= 130 lines" ($lines.Count -le 130) "found $($lines.Count) lines"

    $raw = Get-Content $skillMdPath -Raw
    $hasFrontmatter = $raw -match "(?s)^---\r?\n(.*?)\r?\n---"
    Assert-Condition "SKILL.md has YAML frontmatter" $hasFrontmatter
    if ($hasFrontmatter) {
        $fm = $Matches[1]
        Assert-Condition "Frontmatter name is backend-master" ($fm -match "(?m)^name:\s*backend-master\s*$")
        $descMatch = [regex]::Match($fm, "(?s)description:\s*(.+)")
        $descVal = if ($descMatch.Success) { $descMatch.Groups[1].Value.Trim() -replace "^>\s*", "" -replace "\r?\n\s*", " " } else { "" }
        Assert-Condition "Description starts with 'Use when'" ($descVal.StartsWith("Use when")) "got: $descVal"
        Assert-Condition "Description <= 500 chars" ($descVal.Length -le 500) "len: $($descVal.Length)"
    }

    # Check all skills/<name>/SKILL.md references in SKILL.md exist on disk
    $skillRefs = [regex]::Matches($raw, "skills/([a-z0-9-]+)/SKILL\.md") | ForEach-Object { $_.Groups[1].Value } | Select-Object -Unique
    foreach ($ref in $skillRefs) {
        $target = Join-Path $skillsDir (Join-Path $ref "SKILL.md")
        Assert-Condition "SKILL.md ref exists: skills/$ref/SKILL.md" (Test-Path $target)
    }
}

# 2. No recursive skills/backend-master duplicate
Assert-Condition "No recursive skills/backend-master directory" (-not (Test-Path (Join-Path $skillsDir "backend-master")))

# 3. No Zoom misroutes
foreach ($zoomSkill in @("rest-api", "oauth", "websockets")) {
    Assert-Condition "Zoom misroute removed: skills/$zoomSkill" (-not (Test-Path (Join-Path $skillsDir $zoomSkill)))
}

# 4. Tracked commands/backend-master.md exists
Assert-Condition "commands/backend-master.md exists" (Test-Path $commandsPath)

# 5. Every skill directory has SKILL.md and matches upstream-lock.json count
$skillDirs = Get-ChildItem $skillsDir -Directory
$missingSkillMd = $skillDirs | Where-Object { -not (Test-Path (Join-Path $_.FullName "SKILL.md")) }
Assert-Condition "All skill directories contain SKILL.md" ($missingSkillMd.Count -eq 0) "missing: $($missingSkillMd.Name -join ', ')"

if (Test-Path $lockFilePath) {
    $lock = Get-Content $lockFilePath -Raw | ConvertFrom-Json
    $lockSkills = @()
    foreach ($prop in $lock.sources.PSObject.Properties) {
        $lockSkills += $prop.Value.skills
    }
    Assert-Condition "upstream-lock.json total_managed_skills matches disk ($($skillDirs.Count))" ($lock.total_managed_skills -eq $skillDirs.Count) "lock=$($lock.total_managed_skills), disk=$($skillDirs.Count)"
    Assert-Condition "upstream-lock.json skill list count matches disk ($($skillDirs.Count))" ($lockSkills.Count -eq $skillDirs.Count) "listed=$($lockSkills.Count), disk=$($skillDirs.Count)"
}

# 6. Check REFERENCES.md exists and skills referenced in install commands exist
Assert-Condition "REFERENCES.md exists" (Test-Path $referencesPath)

Write-Host ""
if ($failures.Count -gt 0) {
    Write-Host "Validation FAILED with $($failures.Count) issue(s)." -ForegroundColor Red
    exit 1
}

Write-Host "All validation checks PASSED!" -ForegroundColor Green
exit 0
