<#
.SYNOPSIS
Restore one Codex thread to the current visible context by session id.

.DESCRIPTION
This script updates one row in ~/.codex/state_5.sqlite (table: threads):
- cwd
- model_provider
- archived (set to 0)
- updated_at (optional timestamp bump)

It creates a backup of state_5.sqlite before writing.
#>

param(
    [Parameter(Mandatory = $true)]
    [string]$SessionId,

    [string]$CodexHome = (Join-Path $env:USERPROFILE ".codex"),

    [string]$Cwd = (Get-Location).Path,

    [string]$ModelProvider,

    [switch]$NoTimestampBump,

    [switch]$DryRun
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Escape-SqlString {
    param([string]$Value)
    return $Value.Replace("'", "''")
}

function Invoke-Sqlite {
    param(
        [string]$DatabasePath,
        [string]$Sql
    )

    $output = & sqlite3 $DatabasePath $Sql 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "sqlite3 failed: $output"
    }

    return ($output | Out-String).Trim()
}

function Resolve-ModelProvider {
    param(
        [string]$PreferredProvider,
        [string]$CodexHomePath
    )

    if (-not [string]::IsNullOrWhiteSpace($PreferredProvider)) {
        return $PreferredProvider
    }

    $configPath = Join-Path $CodexHomePath "config.toml"
    if (Test-Path -LiteralPath $configPath) {
        $line = Get-Content -LiteralPath $configPath | Where-Object {
            $_ -match '^\s*model_provider\s*=\s*"([^"]+)"\s*$'
        } | Select-Object -First 1

        if ($line) {
            $match = [regex]::Match($line, '^\s*model_provider\s*=\s*"([^"]+)"\s*$')
            if ($match.Success) {
                return $match.Groups[1].Value
            }
        }
    }

    return "OpenAI"
}

if (-not ($SessionId -match '^[0-9a-zA-Z-]+$')) {
    throw "SessionId format is invalid: $SessionId"
}

$sqlite3 = Get-Command sqlite3 -ErrorAction SilentlyContinue
if (-not $sqlite3) {
    throw "sqlite3 is not found in PATH."
}

$dbPath = Join-Path $CodexHome "state_5.sqlite"
if (-not (Test-Path -LiteralPath $dbPath)) {
    throw "Database not found: $dbPath"
}

$resolvedCwd = (Resolve-Path -LiteralPath $Cwd).Path
if (-not $resolvedCwd.StartsWith("\\?\")) {
    $resolvedCwd = "\\?\" + $resolvedCwd
}

$effectiveProvider = Resolve-ModelProvider -PreferredProvider $ModelProvider -CodexHomePath $CodexHome

$escapedSessionId = Escape-SqlString $SessionId
$escapedCwd = Escape-SqlString $resolvedCwd
$escapedProvider = Escape-SqlString $effectiveProvider

$selectSql = "SELECT id,cwd,model_provider,source,archived,updated_at,rollout_path FROM threads WHERE id='$escapedSessionId';"
$before = Invoke-Sqlite -DatabasePath $dbPath -Sql $selectSql
if ([string]::IsNullOrWhiteSpace($before)) {
    throw "Session not found in threads: $SessionId"
}

Write-Host "Found session:"
Write-Host $before
Write-Host ""
Write-Host "Target values:"
Write-Host "  cwd            = $resolvedCwd"
Write-Host "  model_provider = $effectiveProvider"
Write-Host "  archived       = 0"
Write-Host "  timestamp_bump = $(-not $NoTimestampBump)"
Write-Host ""

if ($DryRun) {
    Write-Host "DryRun enabled. No changes were made."
    exit 0
}

$stamp = Get-Date -Format "yyyy-MM-ddTHH-mm-ss"
$backupPath = Join-Path $CodexHome "state_5.sqlite.bak-$stamp"
Copy-Item -LiteralPath $dbPath -Destination $backupPath -Force

$updatedAtExpr = if ($NoTimestampBump) { "updated_at" } else { "CAST(strftime('%s','now') AS INTEGER)" }
$updateSql = "PRAGMA busy_timeout=5000; UPDATE threads SET cwd='$escapedCwd', model_provider='$escapedProvider', archived=0, updated_at=$updatedAtExpr WHERE id='$escapedSessionId';"
[void](Invoke-Sqlite -DatabasePath $dbPath -Sql $updateSql)

$after = Invoke-Sqlite -DatabasePath $dbPath -Sql $selectSql
Write-Host "Updated session:"
Write-Host $after
Write-Host ""
Write-Host "Backup created:"
Write-Host "  $backupPath"
