param(
    [string]$DumpPath = 'D:\lutonglin\Downloads\模具260617.sql',
    [string]$ComposeFile = $(Join-Path $PSScriptRoot '..\docker-compose.dev.yml'),
    [string]$ComposeProject = $(if ($env:COMPOSE_PROJECT_NAME) { $env:COMPOSE_PROJECT_NAME } else { 'erpsystem-dev' }),
    [string]$Database = 'erp',
    [switch]$Force
)

$ErrorActionPreference = 'Stop'

$Root = Resolve-Path (Join-Path $PSScriptRoot '..')
$ComposeFile = (Resolve-Path -LiteralPath $ComposeFile).Path

if (-not (Test-Path -LiteralPath $DumpPath)) {
    throw "Dump file not found: $DumpPath"
}

function Invoke-Compose {
    param([string[]]$Arguments)
    & docker compose --project-name $ComposeProject -f $ComposeFile @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "docker compose failed: $($Arguments -join ' ')"
    }
}

Push-Location $Root
try {
    $env:ERP_DEV_POSTGRES_PORT = if ($env:ERP_DEV_POSTGRES_PORT) { $env:ERP_DEV_POSTGRES_PORT } else { '15432' }
    $env:ERP_DEV_REDIS_PORT = if ($env:ERP_DEV_REDIS_PORT) { $env:ERP_DEV_REDIS_PORT } else { '16379' }

    Invoke-Compose @('up', '-d', 'postgres')
    Invoke-Compose @('exec', '-T', 'postgres', 'psql', '-U', 'postgres', '-d', 'postgres', '-v', 'ON_ERROR_STOP=1', '-f', '/docker-entrypoint-initdb.d/01-create-dev-databases.sql')

    $tableCount = (& docker compose --project-name $ComposeProject -f $ComposeFile exec -T postgres psql -U postgres -d $Database -tAc "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public';").Trim()
    if ($LASTEXITCODE -ne 0) {
        throw "failed to inspect database: $Database"
    }

    if (-not $Force -and [int]$tableCount -gt 0) {
        throw "Database '$Database' already has $tableCount public tables. Re-run with -Force if you want to import into it."
    }

    $containerId = (& docker compose --project-name $ComposeProject -f $ComposeFile ps -q postgres).Trim()
    if (-not $containerId) {
        throw 'PostgreSQL container not found.'
    }

    $containerDumpPath = '/tmp/erp_import.sql'
    & docker cp $DumpPath "${containerId}:$containerDumpPath"
    if ($LASTEXITCODE -ne 0) {
        throw 'failed to copy dump into PostgreSQL container'
    }

    Invoke-Compose @('exec', '-T', 'postgres', 'psql', '-U', 'postgres', '-d', $Database, '-v', 'ON_ERROR_STOP=1', '-f', $containerDumpPath)
    Invoke-Compose @('exec', '-T', 'postgres', 'rm', '-f', $containerDumpPath)

    Write-Host "Imported ERP dump into docker database '$Database'."
}
finally {
    Pop-Location
}
