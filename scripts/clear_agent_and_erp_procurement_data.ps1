param(
    [switch]$Apply,
    [switch]$SkipAgent,
    [switch]$SkipErpPurchase,
    [switch]$SkipWarehouse,
    [string]$AgentDatabaseUrl,
    [string]$AgentRedisUrl,
    [string]$PostgresHost,
    [int]$PostgresPort,
    [string]$PostgresUser,
    [string]$PostgresPassword,
    [string]$ErpDatabase,
    [string]$DockerComposeProject,
    [string]$MySqlHost,
    [int]$MySqlPort,
    [string]$MySqlUser,
    [string]$MySqlPassword,
    [string]$MySqlDatabase
)

$ErrorActionPreference = "Stop"

$NewScript = Join-Path $PSScriptRoot "clear_all_procurement_runtime_data.ps1"
if (-not (Test-Path $NewScript)) {
    throw "Project cleanup script not found: $NewScript"
}

$legacyKeys = @("MySqlHost", "MySqlPort", "MySqlUser", "MySqlPassword", "MySqlDatabase")
if ($legacyKeys | Where-Object { $PSBoundParameters.ContainsKey($_) }) {
    Write-Warning "MySQL parameters are ignored. ERPsystem now uses the PostgreSQL cleanup entrypoint."
}

$forward = @{}
foreach ($key in @(
    "Apply",
    "SkipAgent",
    "SkipErpPurchase",
    "SkipWarehouse",
    "AgentDatabaseUrl",
    "AgentRedisUrl",
    "PostgresHost",
    "PostgresPort",
    "PostgresUser",
    "PostgresPassword",
    "ErpDatabase",
    "DockerComposeProject"
)) {
    if ($PSBoundParameters.ContainsKey($key)) {
        $forward[$key] = $PSBoundParameters[$key]
    }
}

& $NewScript @forward
exit $LASTEXITCODE
