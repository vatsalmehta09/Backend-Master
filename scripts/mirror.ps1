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
        return
    }

    if (-not (Test-Path $dst)) { New-Item -ItemType Directory -Path $dst -Force | Out-Null }
    Get-ChildItem -Path $src -Recurse | ForEach-Object {
        $rel = [System.IO.Path]::GetRelativePath($src, $_.FullName)
        $destPath = Join-Path $dst $rel
        $skip = ($excludeDirs | Where-Object { $rel -split "[\\/]" -contains $_ }).Count -gt 0 -or ($excludeFiles -contains $_.Name)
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
            if (-not (Test-Path (Join-Path $src $rel))) {
                Remove-Item -Path $_.FullName -Recurse -Force -ErrorAction SilentlyContinue
            }
        }
    }
}
