param(
    [Alias('AgentRoot')]
    [string]$CaiGouRoot = $(Join-Path $PSScriptRoot 'agent'),
    [int]$ErpBackendPort = 9099,
    [int]$ErpFrontendPort = 18080,
    [int]$CaiGouBackendPort = 19080,
    [int]$CaiGouFrontendPort = 19081,
    [int]$DevPostgresPort = 15432,
    [int]$DevRedisPort = 16379,
    [string]$ErpDbHost = $(if ($env:ERP_DB_HOST) { $env:ERP_DB_HOST } else { '192.168.3.5' }),
    [int]$ErpDbPort = $(if ($env:ERP_DB_PORT) { [int]$env:ERP_DB_PORT } else { 15432 }),
    [string]$ErpDbUsername = $(if ($env:ERP_DB_USERNAME) { $env:ERP_DB_USERNAME } else { 'postgres' }),
    [string]$ErpDbPassword = $(if ($env:ERP_DB_PASSWORD) { $env:ERP_DB_PASSWORD } else { 'postgres' }),
    [string]$ErpDbDatabase = $(if ($env:ERP_DB_DATABASE) { $env:ERP_DB_DATABASE } else { 'erp' }),
    [string]$AgentDbHost = $(if ($env:AGENT_DB_HOST) { $env:AGENT_DB_HOST } else { '192.168.3.5' }),
    [int]$AgentDbPort = $(if ($env:AGENT_DB_PORT) { [int]$env:AGENT_DB_PORT } else { 15432 }),
    [string]$AgentDbUsername = $(if ($env:AGENT_DB_USERNAME) { $env:AGENT_DB_USERNAME } else { 'agent' }),
    [string]$AgentDbPassword = $(if ($env:AGENT_DB_PASSWORD) { $env:AGENT_DB_PASSWORD } else { 'agent' }),
    [string]$AgentDbDatabase = $(if ($env:AGENT_DB_DATABASE) { $env:AGENT_DB_DATABASE } else { 'agent' }),
    [string]$AgentAuthDbUsername = $(if ($env:AGENT_AUTH_DB_USERNAME) { $env:AGENT_AUTH_DB_USERNAME } else { 'agent_auth' }),
    [string]$AgentAuthDbPassword = $(if ($env:AGENT_AUTH_DB_PASSWORD) { $env:AGENT_AUTH_DB_PASSWORD } else { 'agent_auth' }),
    [string]$AgentAuthDbDatabase = $(if ($env:AGENT_AUTH_DB_DATABASE) { $env:AGENT_AUTH_DB_DATABASE } else { 'agent_auth' }),
    [string]$RedisHost = $(if ($env:ERP_REDIS_HOST) { $env:ERP_REDIS_HOST } else { '192.168.3.5' }),
    [int]$RedisPort = $(if ($env:ERP_REDIS_PORT) { [int]$env:ERP_REDIS_PORT } else { 16379 }),
    [bool]$StartDevInfra = $(if ($env:START_DEV_INFRA -match '^(1|true|yes)$') { $true } else { $false }),
    [bool]$RunAgentMigrations = $(if ($env:RUN_AGENT_MIGRATIONS -match '^(1|true|yes)$') { $true } else { $false }),
    [string]$DevInfraHost = $(if ($env:ERP_DEV_INFRA_HOST) { $env:ERP_DEV_INFRA_HOST } else { '192.168.3.5' }),
    [switch]$UseSharedDevInfra = $(if ($env:USE_SHARED_DEV_INFRA) { $env:USE_SHARED_DEV_INFRA -match '^(1|true|yes)$' } else { $true }),
    [string]$DevComposeProject = $(if ($env:COMPOSE_PROJECT_NAME) { $env:COMPOSE_PROJECT_NAME } else { 'erpsystem-dev' }),
    [string]$CaiGouComposeProject = $(if ($env:AGENT_COMPOSE_PROJECT) { $env:AGENT_COMPOSE_PROJECT } elseif ($env:CAIGOU_COMPOSE_PROJECT) { $env:CAIGOU_COMPOSE_PROJECT } else { 'agent' }),
    [string]$LanHost = $(if ($env:LAN_HOST) { $env:LAN_HOST } else { '' }),
    [string]$ProcurementAiAdminToken = $(if ($env:PROCUREMENT_AI_ADMIN_TOKEN) { $env:PROCUREMENT_AI_ADMIN_TOKEN } else { 'change-me' }),
    [string]$ErpBackendBaseUrl = $(if ($env:PROCUREMENT_AI_CALLBACK_BASE_URL) { $env:PROCUREMENT_AI_CALLBACK_BASE_URL } else { "http://127.0.0.1:$ErpBackendPort" }),
    [Alias('SkipCaiGouApp')]
    [switch]$SkipAgentApp,
    [switch]$AgentReload,
    [switch]$ErpReload,
    [switch]$NoErpReload
)

$ErrorActionPreference = 'Stop'

function Import-LocalEnvFile {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) {
        return
    }

    foreach ($line in Get-Content -LiteralPath $Path) {
        $trimmed = $line.Trim()
        if ([string]::IsNullOrWhiteSpace($trimmed) -or $trimmed.StartsWith('#')) {
            continue
        }
        $match = [regex]::Match($trimmed, '^(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$')
        if (-not $match.Success) {
            continue
        }
        $key = $match.Groups[1].Value
        $value = $match.Groups[2].Value.Trim()
        if (($value.StartsWith('"') -and $value.EndsWith('"')) -or ($value.StartsWith("'") -and $value.EndsWith("'"))) {
            $value = $value.Substring(1, $value.Length - 2)
        }
        [Environment]::SetEnvironmentVariable($key, $value, 'Process')
    }
}

Import-LocalEnvFile -Path (Join-Path $PSScriptRoot '.env')
Import-LocalEnvFile -Path (Join-Path $PSScriptRoot '.env.local')

if (-not $PSBoundParameters.ContainsKey('ErpBackendPort') -and $env:ERP_BACKEND_PORT) { $ErpBackendPort = [int]$env:ERP_BACKEND_PORT }
if (-not $PSBoundParameters.ContainsKey('ErpFrontendPort') -and $env:ERP_FRONTEND_PORT) { $ErpFrontendPort = [int]$env:ERP_FRONTEND_PORT }
if (-not $PSBoundParameters.ContainsKey('CaiGouBackendPort') -and $env:AGENT_BACKEND_PORT) { $CaiGouBackendPort = [int]$env:AGENT_BACKEND_PORT }
if (-not $PSBoundParameters.ContainsKey('CaiGouFrontendPort') -and $env:AGENT_FRONTEND_PORT) { $CaiGouFrontendPort = [int]$env:AGENT_FRONTEND_PORT }
if (-not $PSBoundParameters.ContainsKey('DevPostgresPort') -and $env:ERP_DEV_POSTGRES_PORT) { $DevPostgresPort = [int]$env:ERP_DEV_POSTGRES_PORT }
if (-not $PSBoundParameters.ContainsKey('DevRedisPort') -and $env:ERP_DEV_REDIS_PORT) { $DevRedisPort = [int]$env:ERP_DEV_REDIS_PORT }
if (-not $PSBoundParameters.ContainsKey('DevInfraHost') -and $env:ERP_DEV_INFRA_HOST) { $DevInfraHost = $env:ERP_DEV_INFRA_HOST }
if (-not $PSBoundParameters.ContainsKey('ErpDbHost') -and $env:ERP_DB_HOST) { $ErpDbHost = $env:ERP_DB_HOST }
if (-not $PSBoundParameters.ContainsKey('ErpDbPort') -and $env:ERP_DB_PORT) { $ErpDbPort = [int]$env:ERP_DB_PORT }
if (-not $PSBoundParameters.ContainsKey('ErpDbUsername') -and $env:ERP_DB_USERNAME) { $ErpDbUsername = $env:ERP_DB_USERNAME }
if (-not $PSBoundParameters.ContainsKey('ErpDbPassword') -and $env:ERP_DB_PASSWORD) { $ErpDbPassword = $env:ERP_DB_PASSWORD }
if (-not $PSBoundParameters.ContainsKey('ErpDbDatabase') -and $env:ERP_DB_DATABASE) { $ErpDbDatabase = $env:ERP_DB_DATABASE }
if (-not $PSBoundParameters.ContainsKey('AgentDbHost') -and $env:AGENT_DB_HOST) { $AgentDbHost = $env:AGENT_DB_HOST }
if (-not $PSBoundParameters.ContainsKey('AgentDbPort') -and $env:AGENT_DB_PORT) { $AgentDbPort = [int]$env:AGENT_DB_PORT }
if (-not $PSBoundParameters.ContainsKey('AgentDbUsername') -and $env:AGENT_DB_USERNAME) { $AgentDbUsername = $env:AGENT_DB_USERNAME }
if (-not $PSBoundParameters.ContainsKey('AgentDbPassword') -and $env:AGENT_DB_PASSWORD) { $AgentDbPassword = $env:AGENT_DB_PASSWORD }
if (-not $PSBoundParameters.ContainsKey('AgentDbDatabase') -and $env:AGENT_DB_DATABASE) { $AgentDbDatabase = $env:AGENT_DB_DATABASE }
if (-not $PSBoundParameters.ContainsKey('AgentAuthDbUsername') -and $env:AGENT_AUTH_DB_USERNAME) { $AgentAuthDbUsername = $env:AGENT_AUTH_DB_USERNAME }
if (-not $PSBoundParameters.ContainsKey('AgentAuthDbPassword') -and $env:AGENT_AUTH_DB_PASSWORD) { $AgentAuthDbPassword = $env:AGENT_AUTH_DB_PASSWORD }
if (-not $PSBoundParameters.ContainsKey('AgentAuthDbDatabase') -and $env:AGENT_AUTH_DB_DATABASE) { $AgentAuthDbDatabase = $env:AGENT_AUTH_DB_DATABASE }
if (-not $PSBoundParameters.ContainsKey('RedisHost') -and $env:ERP_REDIS_HOST) { $RedisHost = $env:ERP_REDIS_HOST }
if (-not $PSBoundParameters.ContainsKey('RedisPort') -and $env:ERP_REDIS_PORT) { $RedisPort = [int]$env:ERP_REDIS_PORT }
if (-not $PSBoundParameters.ContainsKey('UseSharedDevInfra')) {
    $UseSharedDevInfra = if ($env:USE_SHARED_DEV_INFRA) {
        $env:USE_SHARED_DEV_INFRA -match '^(1|true|yes)$'
    }
    else {
        $true
    }
}
if (-not $PSBoundParameters.ContainsKey('DevComposeProject') -and $env:COMPOSE_PROJECT_NAME) { $DevComposeProject = $env:COMPOSE_PROJECT_NAME }
if (-not $PSBoundParameters.ContainsKey('CaiGouComposeProject')) {
    if ($env:AGENT_COMPOSE_PROJECT) { $CaiGouComposeProject = $env:AGENT_COMPOSE_PROJECT }
    elseif ($env:CAIGOU_COMPOSE_PROJECT) { $CaiGouComposeProject = $env:CAIGOU_COMPOSE_PROJECT }
}
if (-not $PSBoundParameters.ContainsKey('LanHost') -and $env:LAN_HOST) { $LanHost = $env:LAN_HOST }
if (-not $PSBoundParameters.ContainsKey('ProcurementAiAdminToken') -and $env:PROCUREMENT_AI_ADMIN_TOKEN) { $ProcurementAiAdminToken = $env:PROCUREMENT_AI_ADMIN_TOKEN }
if (-not $PSBoundParameters.ContainsKey('ErpBackendBaseUrl') -and $env:PROCUREMENT_AI_CALLBACK_BASE_URL) { $ErpBackendBaseUrl = $env:PROCUREMENT_AI_CALLBACK_BASE_URL }

$Root = $PSScriptRoot
$CaiGouRoot = (Resolve-Path -LiteralPath $CaiGouRoot).Path
$ErpBackendRoot = Join-Path $Root 'ruoyi-fastapi-backend'
$ErpFrontendRoot = Join-Path $Root 'ruoyi-fastapi-frontend'
$ComposeFile = Join-Path $Root 'docker-compose.dev.yml'
$RuntimeDir = Join-Path $Root '.runtime\merged'
$LogDir = Join-Path $RuntimeDir 'logs'
$RuntimeToolsDir = Join-Path $Root '.runtime\tools'
$RuntimeToolsBin = Join-Path $RuntimeToolsDir 'bin'
New-Item -ItemType Directory -Force -Path $RuntimeDir, $LogDir | Out-Null
if (Test-Path -LiteralPath $RuntimeToolsBin) {
    $pathParts = @($env:PATH -split ';' | Where-Object { -not [string]::IsNullOrWhiteSpace($_) })
    if ($pathParts -notcontains $RuntimeToolsBin) {
        $env:PATH = "$RuntimeToolsBin;$env:PATH"
    }
}
$DevInfraConnectHost = $(if ($UseSharedDevInfra) { $DevInfraHost.Trim() } else { '127.0.0.1' })

if ([string]::IsNullOrWhiteSpace($DevInfraConnectHost)) {
    throw 'DevInfraHost cannot be empty.'
}

if ($UseSharedDevInfra) {
    if (-not $PSBoundParameters.ContainsKey('ErpDbHost') -and -not $env:ERP_DB_HOST) { $ErpDbHost = $DevInfraConnectHost }
    if (-not $PSBoundParameters.ContainsKey('ErpDbPort') -and -not $env:ERP_DB_PORT) { $ErpDbPort = $DevPostgresPort }
    if (-not $PSBoundParameters.ContainsKey('AgentDbHost') -and -not $env:AGENT_DB_HOST) { $AgentDbHost = $DevInfraConnectHost }
    if (-not $PSBoundParameters.ContainsKey('AgentDbPort') -and -not $env:AGENT_DB_PORT) { $AgentDbPort = $DevPostgresPort }
    if (-not $PSBoundParameters.ContainsKey('RedisHost') -and -not $env:ERP_REDIS_HOST) { $RedisHost = '192.168.3.5' }
    if (-not $PSBoundParameters.ContainsKey('RedisPort') -and -not $env:ERP_REDIS_PORT) { $RedisPort = 16379 }
}
elseif ($StartDevInfra) {
    if (-not $PSBoundParameters.ContainsKey('ErpDbHost') -and -not $env:ERP_DB_HOST) { $ErpDbHost = $DevInfraConnectHost }
    if (-not $PSBoundParameters.ContainsKey('ErpDbPort') -and -not $env:ERP_DB_PORT) { $ErpDbPort = $DevPostgresPort }
    if (-not $PSBoundParameters.ContainsKey('AgentDbHost') -and -not $env:AGENT_DB_HOST) { $AgentDbHost = $DevInfraConnectHost }
    if (-not $PSBoundParameters.ContainsKey('AgentDbPort') -and -not $env:AGENT_DB_PORT) { $AgentDbPort = $DevPostgresPort }
    if (-not $PSBoundParameters.ContainsKey('RedisHost') -and -not $env:ERP_REDIS_HOST) { $RedisHost = '192.168.3.5' }
    if (-not $PSBoundParameters.ContainsKey('RedisPort') -and -not $env:ERP_REDIS_PORT) { $RedisPort = 16379 }
}
else {
    if ([string]::IsNullOrWhiteSpace($ErpDbHost)) { $ErpDbHost = '127.0.0.1' }
    if ($ErpDbPort -le 0) { $ErpDbPort = 15432 }
    if ([string]::IsNullOrWhiteSpace($AgentDbHost)) { $AgentDbHost = $ErpDbHost }
    if ($AgentDbPort -le 0) { $AgentDbPort = $ErpDbPort }
    if ([string]::IsNullOrWhiteSpace($RedisHost)) { $RedisHost = '127.0.0.1' }
    if ($RedisPort -le 0) { $RedisPort = 16379 }
}

if (($UseSharedDevInfra -or $StartDevInfra) -and -not $PSBoundParameters.ContainsKey('ErpDbUsername') -and -not $env:ERP_DB_USERNAME -and $env:ERP_DEV_POSTGRES_USER) {
    $ErpDbUsername = $env:ERP_DEV_POSTGRES_USER
}
if (($UseSharedDevInfra -or $StartDevInfra) -and -not $PSBoundParameters.ContainsKey('ErpDbPassword') -and -not $env:ERP_DB_PASSWORD) {
    $ErpDbPassword = $(if ($env:ERP_DEV_POSTGRES_PASSWORD) { $env:ERP_DEV_POSTGRES_PASSWORD } else { 'postgres' })
}

function Resolve-LanHost {
    param([string]$ConfiguredHost)

    if (-not [string]::IsNullOrWhiteSpace($ConfiguredHost)) {
        return $ConfiguredHost.Trim()
    }

    $virtualAdapterPattern = 'VMware|VirtualBox|vEthernet|WSL|Hyper-V|Docker|Loopback|Tailscale|ZeroTier|Meta'
    $preferredInterfaceIndexes = @()
    try {
        $preferredInterfaceIndexes = Get-NetRoute -DestinationPrefix '0.0.0.0/0' -ErrorAction SilentlyContinue |
            Sort-Object RouteMetric |
            Select-Object -ExpandProperty InterfaceIndex
    }
    catch {
        $preferredInterfaceIndexes = @()
    }

    $candidateAddresses = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
        Where-Object {
            $_.IPAddress -notlike '127.*' -and
            $_.IPAddress -notlike '169.254.*' -and
            $_.IPAddress -notlike '198.18.*' -and
            $_.IPAddress -notlike '198.19.*' -and
            $_.PrefixOrigin -ne 'WellKnown' -and
            $_.AddressState -eq 'Preferred' -and
            $_.InterfaceAlias -notmatch $virtualAdapterPattern
        } |
        Sort-Object `
            @{ Expression = { if ($preferredInterfaceIndexes -contains $_.InterfaceIndex) { 0 } else { 1 } } }, `
            @{ Expression = { if ($_.PrefixOrigin -eq 'Dhcp') { 0 } else { 1 } } }, `
            @{ Expression = { $_.InterfaceMetric } } |
        Select-Object -ExpandProperty IPAddress

    $address = $candidateAddresses |
        Where-Object {
            $_ -like '10.*' -or
            $_ -like '192.168.*' -or
            ($_ -like '172.*' -and $_ -match '^172\.(1[6-9]|2[0-9]|3[0-1])\.')
        } |
        Select-Object -First 1

    if ([string]::IsNullOrWhiteSpace($address)) {
        $address = $candidateAddresses | Select-Object -First 1
    }

    if ([string]::IsNullOrWhiteSpace($address)) {
        return '127.0.0.1'
    }
    return $address
}

function Save-ProcessRecord {
    param(
        [string]$Name,
        [System.Diagnostics.Process]$Process,
        [string]$WorkingDirectory,
        [string]$FilePath,
        [string[]]$ArgumentList
    )

    [pscustomobject]@{
        name = $Name
        pid = $Process.Id
        workingDirectory = $WorkingDirectory
        filePath = $FilePath
        arguments = $ArgumentList
        startedAt = (Get-Date).ToString('o')
    } | ConvertTo-Json -Depth 5 | Set-Content -Path (Join-Path $RuntimeDir "$Name.pid.json") -Encoding UTF8
}

function Set-ProcessEnvironment {
    param([hashtable]$Environment)
    foreach ($key in $Environment.Keys) {
        [Environment]::SetEnvironmentVariable($key, [string]$Environment[$key], 'Process')
    }
}

function Read-LastLogLines {
    param([string]$Path)
    if (Test-Path -LiteralPath $Path) {
        return (Get-Content -LiteralPath $Path -Tail 40 -ErrorAction SilentlyContinue) -join "`n"
    }
    return ''
}

function Start-HiddenProcess {
    param(
        [string]$Name,
        [string]$FilePath,
        [string[]]$ArgumentList,
        [string]$WorkingDirectory,
        [hashtable]$Environment = @{}
    )

    $stdout = Join-Path $LogDir "$Name.out.log"
    $stderr = Join-Path $LogDir "$Name.err.log"
    Set-ProcessEnvironment -Environment $Environment
    $process = Start-Process `
        -FilePath $FilePath `
        -ArgumentList $ArgumentList `
        -WorkingDirectory $WorkingDirectory `
        -WindowStyle Hidden `
        -PassThru `
        -RedirectStandardOutput $stdout `
        -RedirectStandardError $stderr
    Save-ProcessRecord -Name $Name -Process $process -WorkingDirectory $WorkingDirectory -FilePath $FilePath -ArgumentList $ArgumentList
    Write-Host "started $Name pid=$($process.Id)"
}

function Invoke-CommandChecked {
    param(
        [string]$Name,
        [string]$FilePath,
        [string[]]$ArgumentList,
        [string]$WorkingDirectory,
        [hashtable]$Environment = @{}
    )

    $stdout = Join-Path $LogDir "$Name.out.log"
    $stderr = Join-Path $LogDir "$Name.err.log"
    Set-ProcessEnvironment -Environment $Environment
    $process = Start-Process `
        -FilePath $FilePath `
        -ArgumentList $ArgumentList `
        -WorkingDirectory $WorkingDirectory `
        -WindowStyle Hidden `
        -Wait `
        -PassThru `
        -RedirectStandardOutput $stdout `
        -RedirectStandardError $stderr
    if ($process.ExitCode -ne 0) {
        $detail = Read-LastLogLines -Path $stderr
        throw "$Name failed with exit code $($process.ExitCode)`n$detail"
    }
}

function Test-CommandSucceeded {
    param(
        [string]$FilePath,
        [string[]]$ArgumentList,
        [string]$WorkingDirectory = $Root
    )
    $previousLocation = (Get-Location).Path
    try {
        Set-Location -LiteralPath $WorkingDirectory
        & $FilePath @ArgumentList *> $null
        return $LASTEXITCODE -eq 0
    }
    catch {
        return $false
    }
    finally {
        Set-Location -LiteralPath $previousLocation
    }
}

function Get-ListeningProcessIdsByPort {
    param([int]$Port)
    $processIds = @()
    try {
        $connections = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
        if ($connections) {
            $processIds += $connections | ForEach-Object { [int]$_.OwningProcess }
        }
    }
    catch {
        $processIds = @()
    }
    return $processIds | Where-Object { $_ -gt 0 } | Select-Object -Unique
}

function Get-ProcessCommandLine {
    param([int]$ProcessId)
    try {
        $process = Get-CimInstance Win32_Process -Filter "ProcessId=$ProcessId" -ErrorAction Stop
        return [string]$process.CommandLine
    }
    catch {
        return ''
    }
}

function Test-CommandLineBelongsToRepo {
    param([string]$CommandLine)
    if ([string]::IsNullOrWhiteSpace($CommandLine)) {
        return $false
    }
    return $CommandLine.ToLowerInvariant().Contains($Root.ToLowerInvariant())
}

function Test-ProcessBelongsToRepo {
    param([int]$ProcessId)
    $currentId = $ProcessId
    for ($i = 0; $i -lt 8 -and $currentId -gt 0; $i++) {
        try {
            $process = Get-CimInstance Win32_Process -Filter "ProcessId=$currentId" -ErrorAction Stop
        }
        catch {
            return $false
        }
        if (Test-CommandLineBelongsToRepo -CommandLine ([string]$process.CommandLine)) {
            return $true
        }
        $currentId = [int]$process.ParentProcessId
    }
    return $false
}

function Test-PortListening {
    param([int]$Port)
    return @(Get-ListeningProcessIdsByPort -Port $Port).Count -gt 0
}

function Stop-RepoProcessesListeningOnPort {
    param([int]$Port, [string]$Name)
    $processIds = @(Get-ListeningProcessIdsByPort -Port $Port)
    foreach ($processId in $processIds) {
        if (Test-ProcessBelongsToRepo -ProcessId $processId) {
            Write-Host "stopping unhealthy $Name process: port=$Port pid=$processId"
            Stop-Process -Id $processId -Force -ErrorAction SilentlyContinue
        }
    }
}

function Assert-AppPortAvailableOrManaged {
    param([string]$Name, [int]$Port, [string]$HealthUrl = '')
    $processIds = @(Get-ListeningProcessIdsByPort -Port $Port)
    if ($processIds.Count -eq 0) {
        return
    }

    if (-not [string]::IsNullOrWhiteSpace($HealthUrl)) {
        try {
            $response = Invoke-WebRequest -Uri $HealthUrl -UseBasicParsing -TimeoutSec 5
            if ([int]$response.StatusCode -ge 200 -and [int]$response.StatusCode -lt 500) {
                Write-Host "$Name already healthy: $HealthUrl"
                return
            }
        }
        catch {
        }
    }

    foreach ($processId in $processIds) {
        if (Test-ProcessBelongsToRepo -ProcessId $processId) {
            Write-Host "$Name already listening from current repo: port=$Port pid=$processId"
            return
        }
    }

    $details = $processIds | ForEach-Object {
        "pid=$_ command=$(Get-ProcessCommandLine -ProcessId $_)"
    }
    throw "$Name port $Port is already used by a process outside this repo:`n$($details -join "`n")"
}

function Clear-ErpFrontendViteCache {
    $cacheDir = Join-Path $ErpFrontendRoot 'node_modules\.vite'
    if (-not (Test-Path -LiteralPath $cacheDir)) {
        return
    }
    $resolvedCache = (Resolve-Path -LiteralPath $cacheDir).Path
    $resolvedFrontendRoot = (Resolve-Path -LiteralPath $ErpFrontendRoot).Path
    if (-not $resolvedCache.StartsWith($resolvedFrontendRoot, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Refusing to clear Vite cache outside ERP frontend root: $resolvedCache"
    }
    Write-Host "clearing ERP frontend Vite cache: $cacheDir"
    Remove-Item -LiteralPath $cacheDir -Recurse -Force -ErrorAction SilentlyContinue
}

function Clear-AgentFrontendDevCache {
    $agentFrontendRoot = Join-Path $CaiGouRoot 'frontend'
    $cacheDir = Join-Path $agentFrontendRoot '.next\dev'
    if (-not (Test-Path -LiteralPath $cacheDir)) {
        return
    }
    $resolvedCache = (Resolve-Path -LiteralPath $cacheDir).Path
    $resolvedFrontendRoot = (Resolve-Path -LiteralPath $agentFrontendRoot).Path
    if (-not $resolvedCache.StartsWith($resolvedFrontendRoot, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Refusing to clear Agent frontend cache outside Agent frontend root: $resolvedCache"
    }
    Write-Host "clearing Agent frontend Next dev cache: $cacheDir"
    Remove-Item -LiteralPath $cacheDir -Recurse -Force -ErrorAction SilentlyContinue
}

function Test-ErpFrontendDevAppHealthy {
    param([int]$Port)
    try {
        Invoke-WebRequest -Uri "http://127.0.0.1:$Port" -UseBasicParsing -TimeoutSec 3 | Out-Null
    }
    catch {
        return $false
    }

    try {
        Invoke-WebRequest -Uri "http://127.0.0.1:$Port/src/views/login.vue" -UseBasicParsing -TimeoutSec 5 | Out-Null
    }
    catch {
        return $false
    }

    try {
        $response = Invoke-WebRequest -Uri "http://127.0.0.1:$Port/node_modules/.vite/deps/jsencrypt_bin_jsencrypt__min.js" -UseBasicParsing -TimeoutSec 5
        return [int]$response.StatusCode -ge 200 -and [int]$response.StatusCode -lt 400
    }
    catch {
        return $false
    }
}

function Wait-ErpFrontendDevAppHealthy {
    param([int]$Port, [int]$TimeoutSec = 90)
    $deadline = (Get-Date).AddSeconds($TimeoutSec)
    do {
        if (Test-ErpFrontendDevAppHealthy -Port $Port) {
            Write-Host "ERP frontend Vite dependencies healthy: http://127.0.0.1:$Port"
            return
        }
        Start-Sleep -Seconds 2
    } while ((Get-Date) -lt $deadline)
    throw 'ERP frontend HTTP is reachable, but Vite optimized dependencies are still unhealthy.'
}

function Test-AgentFrontendDevAppHealthy {
    param([int]$Port, [string]$BasePath)
    $normalizedBasePath = $BasePath.Trim().TrimEnd('/')
    $chatPath = if ([string]::IsNullOrWhiteSpace($normalizedBasePath)) { '/chat' } else { "$normalizedBasePath/chat" }
    $apiPath = if ([string]::IsNullOrWhiteSpace($normalizedBasePath)) {
        '/api/procurement-agent/sessions/role-queue/purchase_user'
    } else {
        "$normalizedBasePath/api/procurement-agent/sessions/role-queue/purchase_user"
    }
    try {
        $response = Invoke-WebRequest -Uri "http://127.0.0.1:$Port$chatPath" -UseBasicParsing -TimeoutSec 5
        if ([int]$response.StatusCode -lt 200 -or [int]$response.StatusCode -ge 400) {
            return $false
        }
    }
    catch {
        return $false
    }
    return Test-AgentFrontendApiProxyHealthy -Port $Port -Path $apiPath
}

function Test-AgentFrontendApiProxyHealthy {
    param([int]$Port, [string]$Path)
    $url = "http://127.0.0.1:$Port$Path"
    try {
        $response = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 5
        $contentType = [string]$response.Headers['Content-Type']
        return ([int]$response.StatusCode -ge 200 -and [int]$response.StatusCode -lt 400 -and $contentType.ToLowerInvariant().Contains('application/json'))
    }
    catch {
        $webResponse = $_.Exception.Response
        if ($null -eq $webResponse) {
            return $false
        }
        $statusCode = [int]$webResponse.StatusCode
        $contentType = [string]$webResponse.Headers['Content-Type']
        if ([string]::IsNullOrWhiteSpace($contentType) -and $webResponse.ContentType) {
            $contentType = [string]$webResponse.ContentType
        }
        return ($statusCode -in @(401, 403) -and $contentType.ToLowerInvariant().Contains('application/json'))
    }
}

function Wait-AgentFrontendDevAppHealthy {
    param([int]$Port, [string]$BasePath, [int]$TimeoutSec = 90)
    $deadline = (Get-Date).AddSeconds($TimeoutSec)
    do {
        if (Test-AgentFrontendDevAppHealthy -Port $Port -BasePath $BasePath) {
            Write-Host "Agent frontend healthy: http://127.0.0.1:$Port$BasePath/chat"
            return
        }
        Start-Sleep -Seconds 2
    } while ((Get-Date) -lt $deadline)
    throw "Agent frontend health check failed: chat page or /api/procurement-agent proxy is unhealthy."
}

function Test-TcpPort {
    param([string]$HostName, [int]$Port)
    $client = [System.Net.Sockets.TcpClient]::new()
    try {
        $task = $client.ConnectAsync($HostName, $Port)
        return $task.Wait(600)
    }
    catch {
        return $false
    }
    finally {
        $client.Dispose()
    }
}

function Wait-TcpPort {
    param(
        [string]$Name,
        [string]$HostName,
        [int]$Port,
        [int]$TimeoutSec = 60
    )
    $deadline = (Get-Date).AddSeconds($TimeoutSec)
    do {
        if (Test-TcpPort -HostName $HostName -Port $Port) {
            Write-Host "$Name reachable: $HostName`:$Port"
            return
        }
        Start-Sleep -Seconds 1
    } while ((Get-Date) -lt $deadline)
    throw "$Name TCP check failed: $HostName`:$Port"
}

function Wait-Http {
    param(
        [string]$Name,
        [string]$Url,
        [int]$TimeoutSec = 60
    )
    $deadline = (Get-Date).AddSeconds($TimeoutSec)
    do {
        try {
            Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 3 | Out-Null
            Write-Host "$Name healthy: $Url"
            return
        }
        catch {
            Start-Sleep -Seconds 2
        }
    } while ((Get-Date) -lt $deadline)
    throw "$Name health check failed: $Url"
}

function Wait-HttpAny {
    param(
        [string]$Name,
        [string[]]$Urls,
        [int]$TimeoutSec = 60
    )
    $deadline = (Get-Date).AddSeconds($TimeoutSec)
    do {
        foreach ($url in $Urls) {
            try {
                Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 3 | Out-Null
                Write-Host "$Name healthy: $url"
                return
            }
            catch {
            }
        }
        Start-Sleep -Seconds 2
    } while ((Get-Date) -lt $deadline)
    throw "$Name health check failed: $($Urls -join ', ')"
}

function Resolve-BootstrapPython {
    $runtimePython = Join-Path $RuntimeToolsBin 'python.cmd'
    if (Test-Path -LiteralPath $runtimePython) {
        return $runtimePython
    }

    $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if ($null -ne $pythonCommand -and (Test-Path $pythonCommand.Source)) {
        return $pythonCommand.Source
    }

    $pyCommand = Get-Command py -ErrorAction SilentlyContinue
    if ($null -ne $pyCommand) {
        return $pyCommand.Source
    }

    throw 'Python not found. Install Python 3.10+ and make python available on PATH.'
}

function Resolve-UvInvocation {
    $runtimeUv = Join-Path $RuntimeToolsBin 'uv.cmd'
    if (Test-Path -LiteralPath $runtimeUv) {
        return [pscustomobject]@{ FilePath = $runtimeUv; PrefixArgs = @() }
    }

    $uvCommand = Get-Command uv -ErrorAction SilentlyContinue
    if ($null -ne $uvCommand -and (Test-Path $uvCommand.Source)) {
        return [pscustomobject]@{ FilePath = $uvCommand.Source; PrefixArgs = @() }
    }

    $python = Resolve-BootstrapPython
    if (-not (Test-CommandSucceeded -FilePath $python -ArgumentList @('-m', 'uv', '--version') -WorkingDirectory $Root)) {
        Write-Host 'uv module not found; running python -m pip install --upgrade uv...'
        Invoke-CommandChecked `
            -Name 'install-uv' `
            -FilePath $python `
            -ArgumentList @('-m', 'pip', 'install', '--upgrade', 'uv') `
            -WorkingDirectory $Root
    }

    return [pscustomobject]@{ FilePath = $python; PrefixArgs = @('-m', 'uv') }
}

function Invoke-UvChecked {
    param(
        [string]$Name,
        [string[]]$ArgumentList,
        [string]$WorkingDirectory
    )
    $uv = Resolve-UvInvocation
    Invoke-CommandChecked `
        -Name $Name `
        -FilePath $uv.FilePath `
        -ArgumentList @($uv.PrefixArgs + $ArgumentList) `
        -WorkingDirectory $WorkingDirectory
}

function Resolve-NodeCommand {
    $runtimeNode = Join-Path $RuntimeToolsBin 'node.cmd'
    if (Test-Path -LiteralPath $runtimeNode) {
        return $runtimeNode
    }

    foreach ($candidate in @('D:\Nodejs\node.exe', 'C:\Program Files\nodejs\node.exe')) {
        if (Test-Path $candidate) {
            return $candidate
        }
    }
    $nodeCommand = Get-Command node -ErrorAction SilentlyContinue
    if ($nodeCommand) {
        return $nodeCommand.Source
    }
    return 'node.exe'
}

function Resolve-NpmCommand {
    $runtimeNpm = Join-Path $RuntimeToolsBin 'npm.cmd'
    if (Test-Path -LiteralPath $runtimeNpm) {
        return $runtimeNpm
    }

    foreach ($candidate in @('D:\Nodejs\npm.cmd', 'C:\Program Files\nodejs\npm.cmd')) {
        if (Test-Path $candidate) {
            return $candidate
        }
    }
    $npmCommand = Get-Command npm.cmd -ErrorAction SilentlyContinue
    if ($npmCommand) {
        return $npmCommand.Source
    }
    return 'npm.cmd'
}

function Test-NodeDependency {
    param([string]$WorkingDirectory, [string]$ModuleName)
    $node = Resolve-NodeCommand
    return Test-CommandSucceeded -FilePath $node -ArgumentList @('-e', "require.resolve('$ModuleName')") -WorkingDirectory $WorkingDirectory
}

function Ensure-NpmDependency {
    param([string]$Name, [string]$WorkingDirectory, [string]$ModuleName)
    if (Test-NodeDependency -WorkingDirectory $WorkingDirectory -ModuleName $ModuleName) {
        return
    }

    Write-Host "$Name dependencies missing; running npm install..."
    $npm = Resolve-NpmCommand
    $npmCache = Join-Path $WorkingDirectory '.npm-cache'
    New-Item -ItemType Directory -Force -Path $npmCache | Out-Null
    Invoke-CommandChecked `
        -Name "$Name-npm-install" `
        -FilePath $npm `
        -ArgumentList @('install', '--cache', $npmCache) `
        -WorkingDirectory $WorkingDirectory
}

function Ensure-ErpPython {
    $python = Join-Path $ErpBackendRoot '.venv\Scripts\python.exe'
    if (Test-Path $python) {
        return $python
    }

    Write-Host 'ERP backend .venv not found; creating it with uv...'
    Invoke-UvChecked -Name 'erp-uv-venv' -ArgumentList @('venv', '.venv') -WorkingDirectory $ErpBackendRoot
    Invoke-UvChecked -Name 'erp-uv-install' -ArgumentList @('pip', 'install', '--python', $python, '-r', 'requirements.txt') -WorkingDirectory $ErpBackendRoot

    if (-not (Test-Path $python)) {
        throw "ERP backend .venv was not created: $python"
    }
    return $python
}

function Ensure-AgentPython {
    $python = Join-Path $CaiGouRoot '.venv\Scripts\python.exe'
    if (Test-Path $python) {
        return $python
    }

    Write-Host 'Agent .venv not found; running uv sync --frozen...'
    Invoke-UvChecked -Name 'agent-uv-sync' -ArgumentList @('sync', '--frozen') -WorkingDirectory $CaiGouRoot
    if (-not (Test-Path $python)) {
        throw "Agent .venv was not created: $python"
    }
    return $python
}

function Ensure-AgentEnvFile {
    $envFile = Join-Path $CaiGouRoot '.env'
    $example = Join-Path $CaiGouRoot '.env.example'
    if (-not (Test-Path $envFile)) {
        if (-not (Test-Path $example)) {
            throw "Agent .env.example not found: $example"
        }
        Copy-Item -LiteralPath $example -Destination $envFile
        Write-Host 'created Agent .env from .env.example'
    }
}

function Invoke-DockerCompose {
    param([string]$Name, [string[]]$Arguments)
    $composeEnv = @{
        COMPOSE_PROJECT_NAME = $DevComposeProject
        ERP_DEV_POSTGRES_PORT = [string]$DevPostgresPort
        ERP_DEV_REDIS_PORT = [string]$DevRedisPort
    }
    Invoke-CommandChecked `
        -Name $Name `
        -FilePath 'docker' `
        -ArgumentList (@('compose', '--project-name', $DevComposeProject, '-f', $ComposeFile) + $Arguments) `
        -WorkingDirectory $Root `
        -Environment $composeEnv
}

function Start-DevInfra {
    if ($UseSharedDevInfra) {
        Write-Host "Step 1/5 using shared Docker PostgreSQL and Redis: $DevInfraConnectHost"
        Wait-TcpPort -Name 'ERP PostgreSQL' -HostName $ErpDbHost -Port $ErpDbPort -TimeoutSec 60
        Wait-TcpPort -Name 'Agent PostgreSQL' -HostName $AgentDbHost -Port $AgentDbPort -TimeoutSec 60
        Wait-TcpPort -Name 'Redis' -HostName $RedisHost -Port $RedisPort -TimeoutSec 60
        return
    }

    if (-not $StartDevInfra) {
        Write-Host "Step 1/5 using configured PostgreSQL and Redis without Docker Compose..."
        Wait-TcpPort -Name 'ERP PostgreSQL' -HostName $ErpDbHost -Port $ErpDbPort -TimeoutSec 60
        Wait-TcpPort -Name 'Agent PostgreSQL' -HostName $AgentDbHost -Port $AgentDbPort -TimeoutSec 60
        Wait-TcpPort -Name 'Redis' -HostName $RedisHost -Port $RedisPort -TimeoutSec 60
        return
    }

    if (-not (Test-Path $ComposeFile)) {
        throw "docker-compose.dev.yml not found: $ComposeFile"
    }

    Write-Host 'Step 1/5 starting Docker PostgreSQL and using shared Redis...'
    Invoke-DockerCompose -Name 'dev-compose-up' -Arguments @('up', '-d', 'postgres')
    Invoke-DockerCompose -Name 'dev-compose-ensure-db' -Arguments @('exec', '-T', 'postgres', 'psql', '-U', 'postgres', '-d', 'postgres', '-v', 'ON_ERROR_STOP=1', '-f', '/docker-entrypoint-initdb.d/01-create-dev-databases.sql')
    Wait-TcpPort -Name 'Dev PostgreSQL' -HostName $DevInfraConnectHost -Port $DevPostgresPort -TimeoutSec 60
    Wait-TcpPort -Name 'Shared Redis' -HostName $RedisHost -Port $RedisPort -TimeoutSec 60
}

function Copy-Hashtable {
    param([hashtable]$Source)
    $target = @{}
    foreach ($key in $Source.Keys) {
        $target[$key] = $Source[$key]
    }
    return $target
}

function Stop-AgentAppContainers {
    if (-not $StartDevInfra) {
        return
    }

    if ($UseSharedDevInfra) {
        Write-Host 'Skipping legacy Agent app container stop because shared dev infra mode does not require local Docker.'
        return
    }

    $compose = Join-Path $CaiGouRoot 'docker-compose.yml'
    if (-not (Test-Path $compose)) {
        return
    }
    Invoke-CommandChecked `
        -Name 'agent-compose-stop-app' `
        -FilePath 'docker' `
        -ArgumentList @('compose', '--project-name', $CaiGouComposeProject, '-f', $compose, 'stop', 'backend', 'frontend') `
        -WorkingDirectory $CaiGouRoot
}

function Invoke-AgentDatabaseMigrations {
    param([string]$Python)
    if (-not $RunAgentMigrations) {
        Write-Host 'Agent database migrations skipped; using existing database schema.'
        return
    }
    Write-Host 'Agent applying database migrations...'
    Invoke-CommandChecked `
        -Name 'agent-alembic-upgrade' `
        -FilePath $Python `
        -ArgumentList @('-m', 'alembic', 'upgrade', 'head') `
        -WorkingDirectory $CaiGouRoot `
        -Environment $caiGouEnv
}

function Test-AgentDatabaseLogin {
    param([string]$Python)

    $script = @'
import asyncio
import os
import sys
from urllib.parse import urlsplit, urlunsplit

import asyncpg


def to_asyncpg_dsn(value: str) -> str:
    if value.startswith("postgresql+asyncpg://"):
        return "postgresql://" + value[len("postgresql+asyncpg://"):]
    return value


def redact(value: str) -> str:
    parsed = urlsplit(to_asyncpg_dsn(value))
    host = parsed.hostname or ""
    port = f":{parsed.port}" if parsed.port else ""
    username = parsed.username or ""
    path = parsed.path or ""
    netloc = f"{username}:***@{host}{port}" if username else f"{host}{port}"
    return urlunsplit((parsed.scheme, netloc, path, "", ""))


async def check(name: str, raw_dsn: str) -> str | None:
    try:
        connection = await asyncpg.connect(dsn=to_asyncpg_dsn(raw_dsn), timeout=8)
        await connection.fetchval("select 1")
        await connection.close()
        print(f"{name} database login ok: {redact(raw_dsn)}")
        return None
    except Exception as exc:
        return f"{name} database login failed: {redact(raw_dsn)} -> {type(exc).__name__}: {exc}"


async def main() -> int:
    failures = []
    for name, env_name in (("Agent main", "DATABASE_URL"), ("Agent auth", "AUTH_DATABASE_URL")):
        dsn = os.getenv(env_name, "").strip()
        if not dsn:
            failures.append(f"{env_name} is empty.")
            continue
        failure = await check(name, dsn)
        if failure:
            failures.append(failure)

    if failures:
        print("\n".join(failures), file=sys.stderr)
        return 1
    return 0


raise SystemExit(asyncio.run(main()))
'@

    $stdout = Join-Path $LogDir 'agent-db-login-check.out.log'
    $stderr = Join-Path $LogDir 'agent-db-login-check.err.log'
    $scriptPath = Join-Path $RuntimeDir 'agent_db_login_check.py'
    Set-Content -LiteralPath $scriptPath -Value $script -Encoding UTF8
    Set-ProcessEnvironment -Environment $caiGouEnv
    $process = Start-Process `
        -FilePath $Python `
        -ArgumentList @($scriptPath) `
        -WorkingDirectory $CaiGouRoot `
        -WindowStyle Hidden `
        -Wait `
        -PassThru `
        -RedirectStandardOutput $stdout `
        -RedirectStandardError $stderr
    if ($process.ExitCode -ne 0) {
        $detail = Read-LastLogLines -Path $stderr
        throw "Agent database login check failed.`n$detail"
    }
    Get-Content -LiteralPath $stdout | ForEach-Object { Write-Host $_ }
}

function Start-AgentBackendProcess {
    param([string]$Python)

    $agentBackendArgs = @('-m', 'uvicorn', 'backend.app.main:app', '--host', '0.0.0.0', '--port', [string]$CaiGouBackendPort)
    if ($AgentReload) {
        $agentBackendArgs += @('--reload', '--reload-dir', 'backend')
    }
    Start-HiddenProcess `
        -Name 'agent-backend' `
        -FilePath $Python `
        -ArgumentList $agentBackendArgs `
        -WorkingDirectory $CaiGouRoot `
        -Environment $caiGouEnv
}

function Start-AgentApp {
    if ($SkipAgentApp) {
        Write-Host 'Agent app startup skipped.'
        return
    }

    Write-Host 'Step 2/5 starting Agent backend and frontend...'
    Ensure-AgentEnvFile
    Stop-AgentAppContainers

    $python = Ensure-AgentPython
    Test-AgentDatabaseLogin -Python $python
    Invoke-AgentDatabaseMigrations -Python $python

    Assert-AppPortAvailableOrManaged -Name 'Agent backend' -Port $CaiGouBackendPort -HealthUrl "$ProcurementAiBaseUrl/health"
    if (-not (Test-PortListening -Port $CaiGouBackendPort)) {
        Start-AgentBackendProcess -Python $python
    }
    try {
        Wait-Http -Name 'Agent backend' -Url "$ProcurementAiBaseUrl/health" -TimeoutSec 150
    }
    catch {
        Write-Warning "Agent backend did not become healthy on the first attempt: $($_.Exception.Message)"
        Stop-RepoProcessesListeningOnPort -Port $CaiGouBackendPort -Name 'Agent backend'
        Start-Sleep -Seconds 2
        Start-AgentBackendProcess -Python $python
        Wait-Http -Name 'Agent backend' -Url "$ProcurementAiBaseUrl/health" -TimeoutSec 150
    }

    $agentFrontendRoot = Join-Path $CaiGouRoot 'frontend'
    Ensure-NpmDependency -Name 'agent-frontend' -WorkingDirectory $agentFrontendRoot -ModuleName 'next/dist/bin/next'
    $node = Resolve-NodeCommand
    $nextBin = Join-Path $agentFrontendRoot 'node_modules\next\dist\bin\next'
    $frontendEnv = Copy-Hashtable -Source $caiGouEnv
    $frontendEnv['NEXT_PUBLIC_BASE_PATH'] = $AgentWebBasePath
    $frontendEnv['NEXT_PUBLIC_API_PORT'] = [string]$CaiGouBackendPort
    $frontendEnv['AGENT_BACKEND_BASE_URL'] = $ProcurementAiBaseUrl
    $frontendEnv['PROCUREMENT_AI_BASE_URL'] = $ProcurementAiBaseUrl
    $frontendEnv['NEXT_PUBLIC_ERP_ENTRY_URL'] = "http://127.0.0.1:$ErpFrontendPort"
    $frontendEnv['NEXT_PUBLIC_AGENT_STANDALONE_AUTH'] = $(if ($env:NEXT_PUBLIC_AGENT_STANDALONE_AUTH) { $env:NEXT_PUBLIC_AGENT_STANDALONE_AUTH } else { 'false' })
    $frontendEnv['LAN_HOST'] = $ResolvedLanHost
    $frontendEnv['NEXT_ALLOWED_DEV_ORIGINS'] = (@('localhost', '127.0.0.1', $ResolvedLanHost) | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }) -join ','

    Assert-AppPortAvailableOrManaged -Name 'Agent frontend' -Port $CaiGouFrontendPort
    if ((Test-PortListening -Port $CaiGouFrontendPort) -and -not (Test-AgentFrontendDevAppHealthy -Port $CaiGouFrontendPort -BasePath $AgentWebBasePath)) {
        Write-Host "Agent frontend is listening but not serving $AgentWebBasePath; restarting with NEXT_PUBLIC_BASE_PATH..."
        Stop-RepoProcessesListeningOnPort -Port $CaiGouFrontendPort -Name 'Agent frontend'
        Start-Sleep -Seconds 1
    }
    if (-not (Test-PortListening -Port $CaiGouFrontendPort)) {
        Clear-AgentFrontendDevCache
        Start-HiddenProcess `
            -Name 'agent-frontend' `
            -FilePath $node `
            -ArgumentList @($nextBin, 'dev', '--hostname', '0.0.0.0', '--port', [string]$CaiGouFrontendPort) `
            -WorkingDirectory $agentFrontendRoot `
            -Environment $frontendEnv
    }

    Wait-AgentFrontendDevAppHealthy `
        -Port $CaiGouFrontendPort `
        -BasePath $AgentWebBasePath `
        -TimeoutSec 90
}

function Test-ErpDatabaseLogin {
    param([string]$Python)

    $script = @'
import asyncio
import os
import sys

import asyncpg


async def main() -> int:
    db_type = os.getenv("DB_TYPE", "postgresql").strip()
    if db_type != "postgresql":
        print(f"ERP database login check skipped for DB_TYPE={db_type}")
        return 0

    host = os.getenv("DB_HOST", "").strip()
    port = int(os.getenv("DB_PORT", "5432"))
    user = os.getenv("DB_USERNAME", "").strip()
    password = os.getenv("DB_PASSWORD", "")
    database = os.getenv("DB_DATABASE", "").strip()
    target = f"postgresql://{user}:***@{host}:{port}/{database}"

    try:
        connection = await asyncpg.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=database,
            timeout=8,
            statement_cache_size=0,
        )
        await connection.fetchval("select 1")
        await connection.close()
        print(f"ERP database login ok: {target}")
        return 0
    except Exception as exc:
        print(f"ERP database login failed: {target} -> {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


raise SystemExit(asyncio.run(main()))
'@

    $stdout = Join-Path $LogDir 'erp-db-login-check.out.log'
    $stderr = Join-Path $LogDir 'erp-db-login-check.err.log'
    $scriptPath = Join-Path $RuntimeDir 'erp_db_login_check.py'
    Set-Content -LiteralPath $scriptPath -Value $script -Encoding UTF8
    Set-ProcessEnvironment -Environment $erpEnv
    $process = Start-Process `
        -FilePath $Python `
        -ArgumentList @($scriptPath) `
        -WorkingDirectory $ErpBackendRoot `
        -WindowStyle Hidden `
        -Wait `
        -PassThru `
        -RedirectStandardOutput $stdout `
        -RedirectStandardError $stderr
    if ($process.ExitCode -ne 0) {
        $detail = Read-LastLogLines -Path $stderr
        throw "ERP database login check failed.`n$detail"
    }
    Get-Content -LiteralPath $stdout | ForEach-Object { Write-Host $_ }
}

function Start-ErpBackend {
    Write-Host 'Step 3/5 starting ERP backend with uv-managed .venv...'
    $python = Ensure-ErpPython
    Test-ErpDatabaseLogin -Python $python
    Assert-AppPortAvailableOrManaged -Name 'ERP backend' -Port $ErpBackendPort -HealthUrl "http://127.0.0.1:$ErpBackendPort/captchaImage"
    if (-not (Test-PortListening -Port $ErpBackendPort)) {
        Start-HiddenProcess `
            -Name 'erp-backend' `
            -FilePath $python `
            -ArgumentList @('app.py', '--env=dev') `
            -WorkingDirectory $ErpBackendRoot `
            -Environment $erpEnv
    }
    Wait-Http -Name 'ERP backend' -Url "http://127.0.0.1:$ErpBackendPort/captchaImage" -TimeoutSec 90
}

function Start-ErpFrontend {
    Write-Host 'Step 4/5 starting ERP frontend...'
    Ensure-NpmDependency -Name 'erp-frontend' -WorkingDirectory $ErpFrontendRoot -ModuleName 'vite'
    $npm = Resolve-NpmCommand
    Assert-AppPortAvailableOrManaged -Name 'ERP frontend' -Port $ErpFrontendPort
    if ((Test-PortListening -Port $ErpFrontendPort) -and -not (Test-ErpFrontendDevAppHealthy -Port $ErpFrontendPort)) {
        Write-Host 'ERP frontend is listening but Vite optimized deps are unhealthy; restarting after cache cleanup...'
        Stop-RepoProcessesListeningOnPort -Port $ErpFrontendPort -Name 'ERP frontend'
        Start-Sleep -Seconds 1
        Clear-ErpFrontendViteCache
    }
    if (-not (Test-PortListening -Port $ErpFrontendPort)) {
        Clear-ErpFrontendViteCache
        Start-HiddenProcess `
            -Name 'erp-frontend' `
            -FilePath $npm `
            -ArgumentList @('run', 'dev', '--', '--host', '0.0.0.0', '--port', [string]$ErpFrontendPort) `
            -WorkingDirectory $ErpFrontendRoot `
            -Environment $erpFrontendEnv
    }
    Wait-Http -Name 'ERP frontend' -Url "http://127.0.0.1:$ErpFrontendPort" -TimeoutSec 90
    Wait-ErpFrontendDevAppHealthy -Port $ErpFrontendPort -TimeoutSec 90
}

$ResolvedLanHost = Resolve-LanHost -ConfiguredHost $LanHost
$AgentWebBasePath = '/ai/agent'
$ProcurementAiBaseUrl = "http://127.0.0.1:$CaiGouBackendPort"
$ProcurementAiBrowserBaseUrl = "http://$ResolvedLanHost`:$CaiGouBackendPort"
$ProcurementAiWebUpstreamUrl = "http://127.0.0.1:$CaiGouFrontendPort"
$ProcurementAiWebLanUrl = "http://$ResolvedLanHost`:$CaiGouFrontendPort"
$ProcurementAiWebUrl = $AgentWebBasePath

$state = [pscustomobject]@{
    agentRoot = $CaiGouRoot
    caiGouRoot = $CaiGouRoot
    devComposeProject = $DevComposeProject
    useSharedDevInfra = [bool]$UseSharedDevInfra
    devInfraHost = $DevInfraConnectHost
    devPostgresPort = $DevPostgresPort
    devRedisPort = $DevRedisPort
    erpBackendPort = $ErpBackendPort
    erpFrontendPort = $ErpFrontendPort
    caiGouBackendPort = $CaiGouBackendPort
    caiGouFrontendPort = $CaiGouFrontendPort
    procurementAiBaseUrl = $ProcurementAiBaseUrl
    procurementAiBrowserBaseUrl = $ProcurementAiBrowserBaseUrl
    procurementAiWebUrl = $ProcurementAiWebUrl
    procurementAiWebUpstreamUrl = $ProcurementAiWebUpstreamUrl
    procurementAiWebLanUrl = $ProcurementAiWebLanUrl
    erpBackendBaseUrl = $ErpBackendBaseUrl
    agentWebBasePath = $AgentWebBasePath
    lanHost = $ResolvedLanHost
    erpDbHost = $ErpDbHost
    erpDbPort = $ErpDbPort
    erpDbDatabase = $ErpDbDatabase
    agentDbHost = $AgentDbHost
    agentDbPort = $AgentDbPort
    agentDbDatabase = $AgentDbDatabase
    agentAuthDbDatabase = $AgentAuthDbDatabase
    redisHost = $RedisHost
    redisPort = $RedisPort
    startDevInfra = $StartDevInfra
    runAgentMigrations = $RunAgentMigrations
}
$state | ConvertTo-Json | Set-Content -Path (Join-Path $RuntimeDir 'compose_state.json') -Encoding UTF8

$caiGouEnv = @{
    ENV = 'dev'
    ADMIN_TOKEN = $ProcurementAiAdminToken
    PROCUREMENT_TOKEN = $ProcurementAiAdminToken
    PROCUREMENT_BASE_URL = $ErpBackendBaseUrl
    PROCUREMENT_CALLBACK_QUOTE_PATH = '/api/agent/procurement/quote-results'
    PROCUREMENT_CALLBACK_ACCEPTANCE_PATH = '/api/agent/procurement/order-acceptance'
    PROCUREMENT_CALLBACK_EXCEPTION_PATH = '/api/agent/procurement/exceptions'
    PROCUREMENT_CALLBACK_FOLLOWUP_PATH = '/api/agent/procurement/followups'
    PROCUREMENT_DEFAULT_ACCEPTANCE_TIMEOUT_MINUTES = '30'
    SCHEDULING_BASE_URL = $ErpBackendBaseUrl
    PROCUREMENT_AI_ADMIN_TOKEN = $ProcurementAiAdminToken
    PROCUREMENT_AGENT_CALLBACK_TOKEN = $ProcurementAiAdminToken
    DATABASE_URL = "postgresql+asyncpg://$AgentDbUsername`:$AgentDbPassword@$AgentDbHost`:$AgentDbPort/$AgentDbDatabase"
    AUTH_DATABASE_URL = "postgresql+asyncpg://$AgentAuthDbUsername`:$AgentAuthDbPassword@$AgentDbHost`:$AgentDbPort/$AgentAuthDbDatabase"
    REDIS_URL = "redis://$RedisHost`:$RedisPort/0"
    DB_HOST = $ErpDbHost
    DB_PORT = [string]$ErpDbPort
    DB_USERNAME = $ErpDbUsername
    DB_PASSWORD = $ErpDbPassword
    DB_DATABASE = $ErpDbDatabase
}

$erpEnv = @{
    APP_ENV = 'dev'
    APP_PORT = [string]$ErpBackendPort
    APP_RELOAD = $(if ($ErpReload -and -not $NoErpReload) { 'true' } else { 'false' })
    DB_TYPE = 'postgresql'
    DB_HOST = $ErpDbHost
    DB_PORT = [string]$ErpDbPort
    DB_USERNAME = $ErpDbUsername
    DB_PASSWORD = $ErpDbPassword
    DB_DATABASE = $ErpDbDatabase
    DB_POOL_SIZE = '10'
    DB_MAX_OVERFLOW = '5'
    REDIS_HOST = $RedisHost
    REDIS_PORT = [string]$RedisPort
    REDIS_DATABASE = '2'
    COST_DB_ENABLED = $(if ($env:COST_DB_ENABLED) { $env:COST_DB_ENABLED } else { 'true' })
    COST_DB_HOST = $(if ($env:COST_DB_HOST) { $env:COST_DB_HOST } else { $ErpDbHost })
    COST_DB_PORT = $(if ($env:COST_DB_PORT) { $env:COST_DB_PORT } else { [string]$ErpDbPort })
    COST_DB_USERNAME = $(if ($env:COST_DB_USERNAME) { $env:COST_DB_USERNAME } else { 'postgres' })
    COST_DB_PASSWORD = $(if ($env:COST_DB_PASSWORD) { $env:COST_DB_PASSWORD } else { $ErpDbPassword })
    COST_DB_DATABASE = $(if ($env:COST_DB_DATABASE) { $env:COST_DB_DATABASE } else { 'mold_cost_db' })
    OUTSOURCE_DB_ENABLED = $(if ($env:OUTSOURCE_DB_ENABLED) { $env:OUTSOURCE_DB_ENABLED } else { 'true' })
    OUTSOURCE_DB_HOST = $(if ($env:OUTSOURCE_DB_HOST) { $env:OUTSOURCE_DB_HOST } else { $ErpDbHost })
    OUTSOURCE_DB_PORT = $(if ($env:OUTSOURCE_DB_PORT) { $env:OUTSOURCE_DB_PORT } else { [string]$ErpDbPort })
    OUTSOURCE_DB_USERNAME = $(if ($env:OUTSOURCE_DB_USERNAME) { $env:OUTSOURCE_DB_USERNAME } else { 'postgres' })
    OUTSOURCE_DB_PASSWORD = $(if ($env:OUTSOURCE_DB_PASSWORD) { $env:OUTSOURCE_DB_PASSWORD } else { $ErpDbPassword })
    OUTSOURCE_DB_DATABASE = $(if ($env:OUTSOURCE_DB_DATABASE) { $env:OUTSOURCE_DB_DATABASE } else { $ErpDbDatabase })
    WORK_ORDER_BRIDGE_ENABLED = $(if ($env:WORK_ORDER_BRIDGE_ENABLED) { $env:WORK_ORDER_BRIDGE_ENABLED } else { 'false' })
    WORK_ORDER_BRIDGE_REMOTE_PG_HOST = $(if ($env:WORK_ORDER_BRIDGE_REMOTE_PG_HOST) { $env:WORK_ORDER_BRIDGE_REMOTE_PG_HOST } else { $ErpDbHost })
    WORK_ORDER_BRIDGE_REMOTE_PG_PORT = $(if ($env:WORK_ORDER_BRIDGE_REMOTE_PG_PORT) { $env:WORK_ORDER_BRIDGE_REMOTE_PG_PORT } else { [string]$ErpDbPort })
    WORK_ORDER_BRIDGE_REMOTE_PG_USER = $(if ($env:WORK_ORDER_BRIDGE_REMOTE_PG_USER) { $env:WORK_ORDER_BRIDGE_REMOTE_PG_USER } else { 'postgres' })
    WORK_ORDER_BRIDGE_REMOTE_PG_PASSWORD = $(if ($env:WORK_ORDER_BRIDGE_REMOTE_PG_PASSWORD) { $env:WORK_ORDER_BRIDGE_REMOTE_PG_PASSWORD } else { $ErpDbPassword })
    WORK_ORDER_BRIDGE_REMOTE_PG_DB = $(if ($env:WORK_ORDER_BRIDGE_REMOTE_PG_DB) { $env:WORK_ORDER_BRIDGE_REMOTE_PG_DB } else { $ErpDbDatabase })
    REMOTE_PG_HOST = $(if ($env:REMOTE_PG_HOST) { $env:REMOTE_PG_HOST } else { $ErpDbHost })
    REMOTE_PG_PORT = $(if ($env:REMOTE_PG_PORT) { $env:REMOTE_PG_PORT } else { [string]$ErpDbPort })
    REMOTE_PG_USER = $(if ($env:REMOTE_PG_USER) { $env:REMOTE_PG_USER } else { 'postgres' })
    REMOTE_PG_PASSWORD = $(if ($env:REMOTE_PG_PASSWORD) { $env:REMOTE_PG_PASSWORD } else { $ErpDbPassword })
    REMOTE_PG_DB = $(if ($env:REMOTE_PG_DB) { $env:REMOTE_PG_DB } else { 'mold_cost_db' })
    SCHEDULING_EXTERNAL_PROXY_ENABLED = $(if ($env:SCHEDULING_EXTERNAL_PROXY_ENABLED) { $env:SCHEDULING_EXTERNAL_PROXY_ENABLED } else { 'false' })
    SCHEDULING_EXTERNAL_BASE_URL = $(if ($env:SCHEDULING_EXTERNAL_BASE_URL) { $env:SCHEDULING_EXTERNAL_BASE_URL } else { '' })
    SCHEDULING_EXTERNAL_API_TOKEN = $(if ($env:SCHEDULING_EXTERNAL_API_TOKEN) { $env:SCHEDULING_EXTERNAL_API_TOKEN } else { '' })
    PROCUREMENT_AI_BASE_URL = $ProcurementAiBaseUrl
    PROCUREMENT_AI_WEB_URL = $ProcurementAiWebUpstreamUrl
    PROCUREMENT_AI_WEB_BASE_PATH = $AgentWebBasePath
    PROCUREMENT_AI_ADMIN_TOKEN = $ProcurementAiAdminToken
    PROCUREMENT_AGENT_CALLBACK_TOKEN = $ProcurementAiAdminToken
    PROCUREMENT_AI_CALLBACK_BASE_URL = $ErpBackendBaseUrl
}

$erpFrontendEnv = @{
    VITE_AGENT_WEB_URL = $ProcurementAiWebUrl
    VITE_CAIGOU_WEB_URL = $ProcurementAiWebUrl
    VITE_ERP_BACKEND_URL = "http://127.0.0.1:$ErpBackendPort"
}

Start-DevInfra
Start-AgentApp
Start-ErpBackend
Start-ErpFrontend

Write-Host 'Step 5/5 runtime summary...'
& (Join-Path $Root 'scripts\check_runtime.ps1') `
    -Ports $(if ($StartDevInfra -and -not $UseSharedDevInfra) { @($ErpFrontendPort, $ErpBackendPort, $CaiGouBackendPort, $CaiGouFrontendPort, $DevPostgresPort, $DevRedisPort) } else { @($ErpFrontendPort, $ErpBackendPort, $CaiGouBackendPort, $CaiGouFrontendPort) }) `
    -ErpFrontendPort $ErpFrontendPort `
    -ErpBackendPort $ErpBackendPort `
    -AgentBackendPort $CaiGouBackendPort `
    -AgentFrontendPort $CaiGouFrontendPort `
    -RedisHost $RedisHost `
    -RedisPort $RedisPort `
    -ComposeProject $DevComposeProject `
    -ComposeFile $ComposeFile `
    -SkipCompose:($UseSharedDevInfra -or -not $StartDevInfra)

Write-Host ''
Write-Host 'All managed services started.'
Write-Host "ERP frontend: http://127.0.0.1:$ErpFrontendPort"
Write-Host "ERP frontend LAN: http://$ResolvedLanHost`:$ErpFrontendPort"
Write-Host "ERP backend: http://127.0.0.1:$ErpBackendPort"
Write-Host "Agent frontend via ERP proxy: http://127.0.0.1:$ErpFrontendPort$AgentWebBasePath"
Write-Host "Agent frontend direct: $ProcurementAiWebLanUrl"
Write-Host "Agent backend LAN: $ProcurementAiBrowserBaseUrl"
