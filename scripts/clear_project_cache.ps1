param(
    [switch]$DryRun,
    [switch]$IncludeDeps
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$ProjectRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot ".."))
$RootWithSep = $ProjectRoot.TrimEnd("\", "/") + [System.IO.Path]::DirectorySeparatorChar

$DefaultDirs = @(
    ".runtime\uv-cache",
    ".runtime\merged\logs",
    ".runtime\manual-restart-logs",
    ".runtime\tmp",
    "agent\.pytest_cache",
    "agent\.ruff_cache",
    "agent\.mypy_cache",
    "agent\.runtime\tmp",
    "agent\.runtime\uv-cache",
    "agent\.runtime\browser-profile",
    "agent\.runtime\browser-profiles",
    "agent\.runtime\edge-login-profiles",
    "agent\.runtime\edge-profiles",
    "agent\frontend\.next",
    "agent\frontend\playwright-report",
    "agent\frontend\test-results",
    "agent\frontend\node_modules\.cache",
    "agent\frontend\node_modules\.vite",
    "ruoyi-fastapi-backend\.pytest_cache",
    "ruoyi-fastapi-backend\.ruff_cache",
    "ruoyi-fastapi-backend\.mypy_cache",
    "ruoyi-fastapi-backend\logs\2026",
    "ruoyi-fastapi-frontend\.vite",
    "ruoyi-fastapi-frontend\coverage",
    "ruoyi-fastapi-frontend\dist",
    "ruoyi-fastapi-frontend\playwright-report",
    "ruoyi-fastapi-frontend\test-results",
    "ruoyi-fastapi-frontend\node_modules\.cache",
    "ruoyi-fastapi-frontend\node_modules\.vite"
)

$DefaultFiles = @(
    "agent\frontend\tsconfig.tsbuildinfo",
    "ruoyi-fastapi-frontend\tsconfig.tsbuildinfo"
)

$DependencyDirs = @(
    ".venv",
    "agent\.venv",
    "agent\frontend\node_modules",
    "ruoyi-fastapi-backend\.venv",
    "ruoyi-fastapi-frontend\node_modules"
)

$PruneNames = @(".git", ".venv", "node_modules", ".runtime\uv-cache")
$Totals = [ordered]@{
    Dirs = 0
    Files = 0
    Bytes = [int64]0
    Failed = 0
}

function Resolve-InProject {
    param([string]$RelativePath)

    $fullPath = [System.IO.Path]::GetFullPath((Join-Path $ProjectRoot $RelativePath))
    if ($fullPath -ne $ProjectRoot -and -not $fullPath.StartsWith($RootWithSep, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Refusing to remove path outside project: $RelativePath"
    }
    return $fullPath
}

function Format-Size {
    param([int64]$Bytes)

    if ($Bytes -ge 1GB) {
        return "{0:N2} GB" -f ($Bytes / 1GB)
    }
    if ($Bytes -ge 1MB) {
        return "{0:N2} MB" -f ($Bytes / 1MB)
    }
    if ($Bytes -ge 1KB) {
        return "{0:N2} KB" -f ($Bytes / 1KB)
    }
    return "$Bytes B"
}

function Get-PathStats {
    param([string]$Path)

    if (-not (Test-Path -LiteralPath $Path)) {
        return [pscustomobject]@{ Dirs = 0; Files = 0; Bytes = [int64]0 }
    }

    $item = Get-Item -LiteralPath $Path -Force
    if (-not $item.PSIsContainer) {
        return [pscustomobject]@{ Dirs = 0; Files = 1; Bytes = [int64]$item.Length }
    }

    $files = @(Get-ChildItem -LiteralPath $Path -Recurse -Force -File -ErrorAction SilentlyContinue)
    $dirs = @(Get-ChildItem -LiteralPath $Path -Recurse -Force -Directory -ErrorAction SilentlyContinue)
    $bytes = [int64](($files | Measure-Object Length -Sum).Sum)
    return [pscustomobject]@{ Dirs = ($dirs.Count + 1); Files = $files.Count; Bytes = $bytes }
}

function Remove-SafePath {
    param(
        [string]$RelativePath,
        [string]$Label = $RelativePath
    )

    $fullPath = Resolve-InProject $RelativePath
    if (-not (Test-Path -LiteralPath $fullPath)) {
        return
    }

    try {
        $stats = Get-PathStats $fullPath
        if ($DryRun) {
            Write-Host ("[dry-run] {0} ({1}, files={2})" -f $Label, (Format-Size $stats.Bytes), $stats.Files)
            return
        }

        Remove-Item -LiteralPath $fullPath -Recurse -Force
        $Totals.Dirs += $stats.Dirs
        $Totals.Files += $stats.Files
        $Totals.Bytes += $stats.Bytes
        Write-Host ("[ok] {0} ({1}, files={2})" -f $Label, (Format-Size $stats.Bytes), $stats.Files)
    }
    catch {
        $Totals.Failed += 1
        Write-Warning ("Failed to remove {0}: {1}" -f $Label, $_.Exception.Message)
    }
}

function Test-PrunedPath {
    param([string]$FullPath)

    $relative = $FullPath.Substring($RootWithSep.Length)
    foreach ($name in $PruneNames) {
        if ($relative -eq $name -or $relative.StartsWith($name + [System.IO.Path]::DirectorySeparatorChar, [System.StringComparison]::OrdinalIgnoreCase)) {
            return $true
        }
        if ($relative -match ("(^|[\\/])" + [regex]::Escape($name) + "([\\/]|$)")) {
            return $true
        }
    }
    return $false
}

Write-Host "[cache] project: $ProjectRoot"
if ($DryRun) {
    Write-Host "[cache] dry run only"
}

foreach ($relativePath in $DefaultDirs) {
    Remove-SafePath $relativePath
}

foreach ($relativePath in $DefaultFiles) {
    Remove-SafePath $relativePath
}

$pythonCacheDirs = Get-ChildItem -LiteralPath $ProjectRoot -Directory -Recurse -Force -Filter "__pycache__" -ErrorAction SilentlyContinue |
    Where-Object { -not (Test-PrunedPath $_.FullName) } |
    Sort-Object FullName -Descending

foreach ($dir in $pythonCacheDirs) {
    $relativePath = $dir.FullName.Substring($RootWithSep.Length)
    Remove-SafePath $relativePath "__pycache__: $relativePath"
}

if ($IncludeDeps) {
    foreach ($relativePath in $DependencyDirs) {
        Remove-SafePath $relativePath
    }
}
else {
    Write-Host "[cache] dependency folders kept. Use -IncludeDeps to remove node_modules and .venv."
}

if ($Totals.Failed -gt 0) {
    Write-Warning ("Finished with {0} failed path(s)." -f $Totals.Failed)
}

Write-Host ("[cache] done: removed dirs={0}, files={1}, freed={2}" -f $Totals.Dirs, $Totals.Files, (Format-Size $Totals.Bytes))
