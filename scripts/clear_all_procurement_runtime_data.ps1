param(
    [switch]$Apply,
    [switch]$SkipAgent,
    [switch]$SkipErpPurchase,
    [switch]$SkipWarehouse,
    [string]$AgentDatabaseUrl,
    [string]$AgentRedisUrl,
    [string]$PostgresHost = "127.0.0.1",
    [int]$PostgresPort = 15432,
    [string]$PostgresUser = "postgres",
    [string]$PostgresPassword = "postgres",
    [string]$ErpDatabase = "erp",
    [string]$DockerComposeProject = "erpsystem-dev"
)

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$AgentRoot = Join-Path $Root "agent"
$ComposeFile = Join-Path $Root "docker-compose.dev.yml"

if (-not $PSBoundParameters.ContainsKey("PostgresPort") -and $env:ERP_DEV_POSTGRES_PORT) {
    $PostgresPort = [int]$env:ERP_DEV_POSTGRES_PORT
}
elseif (-not $PSBoundParameters.ContainsKey("PostgresPort") -and $env:ERP_DB_PORT) {
    $PostgresPort = [int]$env:ERP_DB_PORT
}
if (-not $PSBoundParameters.ContainsKey("PostgresHost") -and $env:ERP_DB_HOST) {
    $PostgresHost = $env:ERP_DB_HOST
}
if (-not $PSBoundParameters.ContainsKey("PostgresUser") -and $env:ERP_DEV_POSTGRES_USER) {
    $PostgresUser = $env:ERP_DEV_POSTGRES_USER
}
elseif (-not $PSBoundParameters.ContainsKey("PostgresUser") -and $env:ERP_DB_USERNAME) {
    $PostgresUser = $env:ERP_DB_USERNAME
}
if (-not $PSBoundParameters.ContainsKey("PostgresPassword") -and $env:ERP_DEV_POSTGRES_PASSWORD) {
    $PostgresPassword = $env:ERP_DEV_POSTGRES_PASSWORD
}
elseif (-not $PSBoundParameters.ContainsKey("PostgresPassword") -and $env:ERP_DB_PASSWORD) {
    $PostgresPassword = $env:ERP_DB_PASSWORD
}
if (-not $PSBoundParameters.ContainsKey("ErpDatabase") -and $env:ERP_DEV_ERP_DATABASE) {
    $ErpDatabase = $env:ERP_DEV_ERP_DATABASE
}
elseif (-not $PSBoundParameters.ContainsKey("ErpDatabase") -and $env:ERP_DB_DATABASE) {
    $ErpDatabase = $env:ERP_DB_DATABASE
}

if ($Apply -and ($SkipAgent -or $SkipErpPurchase -or $SkipWarehouse)) {
    throw "Committed procurement cleanup must run as one ERP + Agent transaction. Do not use -SkipAgent, -SkipErpPurchase, or -SkipWarehouse with -Apply."
}

function Resolve-AgentPython {
    $venvPython = Join-Path $AgentRoot ".venv\Scripts\python.exe"
    if (Test-Path $venvPython) {
        return $venvPython
    }
    $python = Get-Command python -ErrorAction SilentlyContinue
    if ($python) {
        return $python.Source
    }
    throw "Python was not found. Create agent\\.venv or add python.exe to PATH."
}

function Convert-ToDryRunSql {
    param(
        [string]$Sql,
        [string]$SqlPath
    )

    if ($Apply) {
        return $Sql
    }

    $options = [System.Text.RegularExpressions.RegexOptions]::IgnoreCase `
        -bor [System.Text.RegularExpressions.RegexOptions]::Multiline `
        -bor [System.Text.RegularExpressions.RegexOptions]::RightToLeft
    $converted = [regex]::Replace($Sql, "^\s*COMMIT\s*;\s*$", "ROLLBACK;", $options)
    if ($converted -eq $Sql) {
        throw "Cannot dry-run SQL without a final COMMIT statement: $SqlPath"
    }
    return $converted
}

function Invoke-PostgresSqlText {
    param(
        [string]$Sql,
        [string]$Name
    )

    $psql = Get-Command psql -ErrorAction SilentlyContinue
    if ($psql) {
        $previousPassword = $env:PGPASSWORD
        $env:PGPASSWORD = $PostgresPassword
        try {
            $Sql | & $psql.Source `
                "--host=$PostgresHost" `
                "--port=$PostgresPort" `
                "--username=$PostgresUser" `
                "--dbname=$ErpDatabase" `
                "--set=ON_ERROR_STOP=1"
            if ($LASTEXITCODE -ne 0) {
                throw "$Name failed through psql."
            }
        }
        finally {
            $env:PGPASSWORD = $previousPassword
        }
        return
    }

    $docker = Get-Command docker -ErrorAction SilentlyContinue
    if ($docker -and (Test-Path $ComposeFile)) {
        $Sql | & $docker.Source compose `
            --project-name $DockerComposeProject `
            -f $ComposeFile `
            exec -T postgres `
            psql -U $PostgresUser -d $ErpDatabase -v ON_ERROR_STOP=1
        if ($LASTEXITCODE -ne 0) {
            throw "$Name failed through docker compose psql."
        }
        return
    }

    throw "Neither psql nor docker compose is available for ERP database cleanup."
}

function Invoke-PostgresSqlFile {
    param(
        [string]$Name,
        [string]$SqlPath
    )

    if (-not (Test-Path $SqlPath)) {
        throw "SQL file not found: $SqlPath"
    }

    $mode = if ($Apply) { "APPLY" } else { "DRY-RUN" }
    Write-Host ""
    Write-Host "$Name [$mode]"
    if (-not $Apply) {
        Write-Host "Final COMMIT is replaced with ROLLBACK for this run."
    }

    $sql = Get-Content -Raw -Encoding UTF8 $SqlPath
    $sql = Convert-ToDryRunSql -Sql $sql -SqlPath $SqlPath
    Invoke-PostgresSqlText -Sql $sql -Name $Name
}

function Invoke-AgentCleanup {
    $script = Join-Path $AgentRoot "scripts\dev\cleanup_procurement_orders.py"
    if (-not (Test-Path $script)) {
        throw "Agent cleanup script not found: $script"
    }

    $python = Resolve-AgentPython
    $args = @("scripts\dev\cleanup_procurement_orders.py", "--include-inquiries")
    if ($Apply) {
        $args += "--confirm"
    }
    if ($AgentDatabaseUrl) {
        $args += @("--database-url", $AgentDatabaseUrl)
    }
    if ($AgentRedisUrl) {
        $args += @("--redis-url", $AgentRedisUrl)
    }

    $mode = if ($Apply) { "APPLY" } else { "DRY-RUN" }
    Write-Host ""
    Write-Host "Agent procurement runtime cleanup [$mode]"
    Push-Location $AgentRoot
    try {
        & $python @args
        if ($LASTEXITCODE -ne 0) {
            throw "Agent procurement cleanup failed."
        }
    }
    finally {
        Pop-Location
    }
}

$mode = if ($Apply) { "APPLY" } else { "DRY-RUN" }
Write-Host "Project procurement cleanup mode: $mode"
Write-Host "ERP database: $PostgresUser@$PostgresHost`:$PostgresPort/$ErpDatabase"
if (-not $Apply) {
    Write-Host "No ERP SQL changes will be committed. Re-run with -Apply to clear data."
}

if (-not $SkipAgent) {
    Invoke-AgentCleanup
}

if (-not $SkipErpPurchase) {
    Invoke-PostgresSqlFile `
        -Name "ERP purchase order/task cleanup" `
        -SqlPath (Join-Path $Root "ruoyi-fastapi-backend\sql\采购清数据.sql")
}

if (-not $SkipWarehouse) {
    Invoke-PostgresSqlFile `
        -Name "ERP warehouse inventory cleanup" `
        -SqlPath (Join-Path $Root "ruoyi-fastapi-backend\sql\仓库清数据.sql")
}

Write-Host ""
if ($Apply) {
    Write-Host "Done. Procurement runtime data and warehouse inventory runtime data were cleared."
}
else {
    Write-Host "Dry-run complete. No ERP SQL changes were committed."
}
