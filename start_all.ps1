param(
    [Alias('AgentRoot')]
    [string]$CaiGouRoot = $(Join-Path (Join-Path $PSScriptRoot 'ruoyi-fastapi-backend') 'agent'),
    [int]$CaiGouBackendPort = 19080,
    [int]$CaiGouFrontendPort = 19081,
    [string]$CaiGouComposeProject = $(if ($env:AGENT_COMPOSE_PROJECT) { $env:AGENT_COMPOSE_PROJECT } elseif ($env:CAIGOU_COMPOSE_PROJECT) { $env:CAIGOU_COMPOSE_PROJECT } else { 'agent' }),
    [string]$LanHost = $(if ($env:LAN_HOST) { $env:LAN_HOST } else { '' }),
    [string]$ProcurementAiAdminToken = $(if ($env:PROCUREMENT_AI_ADMIN_TOKEN) { $env:PROCUREMENT_AI_ADMIN_TOKEN } else { 'change-me' }),
    [string]$ErpBackendBaseUrl = $(if ($env:PROCUREMENT_AI_CALLBACK_BASE_URL) { $env:PROCUREMENT_AI_CALLBACK_BASE_URL } else { 'http://127.0.0.1:9099' }),
    [switch]$SkipCaiGouApp
)

$ErrorActionPreference = 'Stop'  

$Root = $PSScriptRoot
$RuntimeDir = Join-Path $Root '.runtime\merged'
$LogDir = Join-Path $RuntimeDir 'logs'
New-Item -ItemType Directory -Force -Path $RuntimeDir, $LogDir | Out-Null

function Resolve-LanHost {
    param([string]$ConfiguredHost)

    if (-not [string]::IsNullOrWhiteSpace($ConfiguredHost)) {
        return $ConfiguredHost.Trim()
    }

    $candidateAddresses = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
        Where-Object {
            $_.IPAddress -notlike '127.*' -and
            $_.IPAddress -notlike '169.254.*' -and
            $_.IPAddress -notlike '198.18.*' -and
            $_.IPAddress -notlike '198.19.*' -and
            $_.PrefixOrigin -ne 'WellKnown'
        } |
        Sort-Object InterfaceMetric |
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

$ResolvedLanHost = Resolve-LanHost -ConfiguredHost $LanHost
$AgentWebBasePath = '/ai/agent'
$ProcurementAiBaseUrl = "http://127.0.0.1:$CaiGouBackendPort"
$ProcurementAiBrowserBaseUrl = "http://$ResolvedLanHost`:$CaiGouBackendPort"
$ProcurementAiWebUpstreamUrl = "http://127.0.0.1:$CaiGouFrontendPort"
$ProcurementAiWebLanUrl = "http://$ResolvedLanHost`:$CaiGouFrontendPort"
$ProcurementAiWebUrl = $AgentWebBasePath

function Save-ProcessRecord {
    param(
        [string]$Name,
        [System.Diagnostics.Process]$Process,
        [string]$WorkingDirectory
    )
    [pscustomobject]@{
        name = $Name
        pid = $Process.Id
        workingDirectory = $WorkingDirectory
        startedAt = (Get-Date).ToString('o')
    } | ConvertTo-Json | Set-Content -Path (Join-Path $RuntimeDir "$Name.pid.json") -Encoding UTF8
}

function Start-BatScript {
    param(
        [string]$Name,
        [string]$ScriptPath,
        [hashtable]$Environment = @{}
    )
    if (-not (Test-Path $ScriptPath)) {
        throw "$Name script not found: $ScriptPath"
    }
    foreach ($key in $Environment.Keys) {
        [Environment]::SetEnvironmentVariable($key, [string]$Environment[$key], 'Process')
    }
    $process = Start-Process `
        -FilePath 'cmd.exe' `
        -ArgumentList @('/k', "`"$ScriptPath`"") `
        -WorkingDirectory $Root `
        -WindowStyle Normal `
        -PassThru
    Save-ProcessRecord -Name $Name -Process $process -WorkingDirectory $Root
    Write-Host "started $Name pid=$($process.Id) script=$ScriptPath"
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
    foreach ($key in $Environment.Keys) {
        [Environment]::SetEnvironmentVariable($key, [string]$Environment[$key], 'Process')
    }
    $process = Start-Process `
        -FilePath $FilePath `
        -ArgumentList $ArgumentList `
        -WorkingDirectory $WorkingDirectory `
        -WindowStyle Hidden `
        -PassThru `
        -RedirectStandardOutput $stdout `
        -RedirectStandardError $stderr
    Save-ProcessRecord -Name $Name -Process $process -WorkingDirectory $WorkingDirectory
    Write-Host "started $Name pid=$($process.Id)"
}

function Invoke-CommandChecked {
    param(
        [string]$Name,
        [string]$FilePath,
        [string[]]$ArgumentList,
        [string]$WorkingDirectory
    )
    $stdout = Join-Path $LogDir "$Name.out.log"
    $stderr = Join-Path $LogDir "$Name.err.log"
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
        $detail = ''
        if (Test-Path $stderr) {
            $detail = (Get-Content -Path $stderr -Tail 40 -ErrorAction SilentlyContinue) -join "`n"
        }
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

function Test-PortListening {
    param([int]$Port)
    $connection = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
        Select-Object -First 1
    return $null -ne $connection
}

function Get-AgentProjectSetting {
    param(
        [string]$Name,
        [string]$Default
    )

    foreach ($fileName in @('.env', '.env.example')) {
        $path = Join-Path $CaiGouRoot $fileName
        if (-not (Test-Path $path)) {
            continue
        }
        $line = Get-Content -LiteralPath $path -ErrorAction SilentlyContinue |
            Where-Object { $_ -match "^\s*$([regex]::Escape($Name))\s*=" } |
            Select-Object -Last 1
        if (-not $line) {
            continue
        }
        $parts = $line -split '=', 2
        if ($parts.Count -lt 2) {
            continue
        }
        $value = $parts[1].Trim()
        if (($value.StartsWith('"') -and $value.EndsWith('"')) -or ($value.StartsWith("'") -and $value.EndsWith("'"))) {
            $value = $value.Substring(1, $value.Length - 2)
        }
        if (-not [string]::IsNullOrWhiteSpace($value)) {
            return $value
        }
    }

    return $Default
}

function Get-AgentCondaEnvPythonPath {
    param([string]$EnvName)

    if ([string]::IsNullOrWhiteSpace($EnvName)) {
        return $null
    }

    $roots = @()
    if (-not [string]::IsNullOrWhiteSpace($env:CONDA_ENVS_PATH)) {
        $roots += $env:CONDA_ENVS_PATH -split ';' | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }
    }
    $roots += @(
        (Join-Path $env:USERPROFILE '.conda\envs'),
        (Join-Path $env:USERPROFILE 'miniconda3\envs'),
        (Join-Path $env:USERPROFILE 'anaconda3\envs'),
        'C:\ProgramData\miniconda3\envs',
        'C:\ProgramData\anaconda3\envs'
    )

    foreach ($root in ($roots | Select-Object -Unique)) {
        $candidate = Join-Path $root "$EnvName\python.exe"
        if (Test-Path $candidate) {
            return $candidate
        }
    }

    return $null
}

function Resolve-AgentBootstrapPython {
    $pythonEnv = Get-AgentProjectSetting -Name 'PYTHON_ENV' -Default ''
    if (-not [string]::IsNullOrWhiteSpace($pythonEnv)) {
        foreach ($candidate in @(
                (Join-Path $pythonEnv 'python.exe'),
                (Join-Path $pythonEnv 'Scripts\python.exe')
            )) {
            if (Test-Path $candidate) {
                Write-Host "using Agent PYTHON_ENV bootstrap: $candidate"
                return $candidate
            }
        }
        throw "Configured PYTHON_ENV does not contain python.exe: $pythonEnv"
    }

    $condaEnv = Get-AgentProjectSetting -Name 'CONDA_ENV' -Default 'rljqlc'
    $condaPython = Get-AgentCondaEnvPythonPath -EnvName $condaEnv
    if (-not [string]::IsNullOrWhiteSpace($condaPython)) {
        Write-Host "using Agent conda bootstrap ($condaEnv): $condaPython"
        return $condaPython
    }

    $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if ($null -ne $pythonCommand -and (Test-Path $pythonCommand.Source)) {
        Write-Host "using Agent PATH bootstrap: $($pythonCommand.Source)"
        return $pythonCommand.Source
    }

    throw @"
Agent Python not found. Configure one of:
  1. CONDA_ENV=rljqlc in $($CaiGouRoot)\.env
  2. PYTHON_ENV=C:\path\to\conda\envs\rljqlc in .env
  3. Add python to PATH
"@
}

function Ensure-AgentEnvFile {
    $envFile = Join-Path $CaiGouRoot '.env'
    $example = Join-Path $CaiGouRoot '.env.example'
    if (-not (Test-Path $envFile)) {
        if (-not (Test-Path $example)) {
            throw "Agent .env.example not found: $example"
        }
        Copy-Item -LiteralPath $example -Destination $envFile
        Write-Host "created Agent .env from .env.example"
    }

    $content = Get-Content -LiteralPath $envFile -Raw
    $updated = $content.
        Replace(
            'postgresql+asyncpg://platform1:platform1@localhost:19432/platform1',
            'postgresql+asyncpg://agent:agent@localhost:19432/agent'
        ).
        Replace(
            'postgresql+asyncpg://platform1_auth:platform1_auth@localhost:19433/platform1_auth',
            'postgresql+asyncpg://agent_auth:agent_auth@localhost:19433/agent_auth'
        )
    if ($updated -ne $content) {
        Set-Content -LiteralPath $envFile -Value $updated -Encoding UTF8
        Write-Host 'updated Agent .env legacy database URLs'
    }
}

function Ensure-AgentPython {
    $python = Join-Path $CaiGouRoot '.venv\Scripts\python.exe'
    if (Test-Path $python) {
        return $python
    }

    $bootstrapPython = Resolve-AgentBootstrapPython
    if (-not (Test-CommandSucceeded -FilePath $bootstrapPython -ArgumentList @('-m', 'uv', '--version') -WorkingDirectory $CaiGouRoot)) {
        Write-Host 'Python uv module not found; running python -m pip install --upgrade uv...'
        Invoke-CommandChecked `
            -Name 'agent-install-uv' `
            -FilePath $bootstrapPython `
            -ArgumentList @('-m', 'pip', 'install', '--upgrade', 'uv') `
            -WorkingDirectory $CaiGouRoot
    }
    Write-Host 'Agent .venv not found; running python -m uv sync --frozen...'
    Invoke-CommandChecked `
        -Name 'agent-uv-sync' `
        -FilePath $bootstrapPython `
        -ArgumentList @('-m', 'uv', 'sync', '--frozen') `
        -WorkingDirectory $CaiGouRoot
    if (-not (Test-Path $python)) {
        throw "Agent .venv was not created: $python"
    }
    return $python
}

function Ensure-AgentFrontendDeps {
    $frontendDir = Join-Path $CaiGouRoot 'frontend'
    $nextBin = Join-Path $frontendDir 'node_modules\next\dist\bin\next'
    if (Test-Path $nextBin) {
        return $nextBin
    }
    Write-Host 'Agent frontend dependencies not found; running npm install...'
    $npm = if (Test-Path 'D:\Nodejs\npm.cmd') { 'D:\Nodejs\npm.cmd' } else { 'npm.cmd' }
    $npmCache = Join-Path $frontendDir '.npm-cache'
    New-Item -ItemType Directory -Force -Path $npmCache | Out-Null
    Invoke-CommandChecked `
        -Name 'agent-npm-install' `
        -FilePath $npm `
        -ArgumentList @('install', '--cache', $npmCache) `
        -WorkingDirectory $frontendDir
    if (-not (Test-Path $nextBin)) {
        throw "Agent frontend dependencies were not installed: $nextBin"
    }
    return $nextBin
}

function Start-CaiGouInfra {
    $compose = Join-Path $CaiGouRoot 'docker-compose.yml'
    if (-not (Test-Path $compose)) {
        throw "Agent docker-compose.yml not found: $compose"
    }
    Invoke-CommandChecked `
        -Name 'agent-compose-infra' `
        -FilePath 'docker' `
        -ArgumentList @('compose', '--project-name', $CaiGouComposeProject, '-f', $compose, 'up', '-d', 'db', 'auth_db', 'redis') `
        -WorkingDirectory $CaiGouRoot
}

function Start-CaiGouApp {
    if ($SkipCaiGouApp) {
        Write-Host 'Agent app startup skipped.'
        return
    }

    Ensure-AgentEnvFile
    $python = Ensure-AgentPython

    Invoke-CommandChecked `
        -Name 'agent-alembic' `
        -FilePath $python `
        -ArgumentList @('-m', 'alembic', 'upgrade', 'head') `
        -WorkingDirectory $CaiGouRoot

    if (-not (Test-PortListening -Port $CaiGouBackendPort)) {
        Start-HiddenProcess `
            -Name 'agent-backend' `
            -FilePath $python `
            -ArgumentList @('-m', 'uvicorn', 'backend.app.main:app', '--host', '0.0.0.0', '--port', [string]$CaiGouBackendPort) `
            -WorkingDirectory $CaiGouRoot `
            -Environment $caiGouEnv
    }
    Wait-Http -Name 'Agent backend' -Url "$ProcurementAiBaseUrl/health" -TimeoutSec 60

    $frontendDir = Join-Path $CaiGouRoot 'frontend'
    $nextBin = Ensure-AgentFrontendDeps
    $node = if (Test-Path 'D:\Nodejs\node.exe') { 'D:\Nodejs\node.exe' } else { 'node.exe' }
    if (-not (Test-PortListening -Port $CaiGouFrontendPort)) {
        Start-HiddenProcess `
            -Name 'agent-frontend' `
            -FilePath $node `
            -ArgumentList @($nextBin, 'dev', '--hostname', '0.0.0.0', '--port', [string]$CaiGouFrontendPort) `
            -WorkingDirectory $frontendDir `
            -Environment @{
                AGENT_BACKEND_BASE_URL = $ProcurementAiBaseUrl
                NEXT_PUBLIC_API_PORT = [string]$CaiGouBackendPort
                NEXT_PUBLIC_BASE_PATH = $AgentWebBasePath
            }
    }
    Wait-Http -Name 'Agent frontend' -Url "http://127.0.0.1:$CaiGouFrontendPort$AgentWebBasePath/chat" -TimeoutSec 90
}

$state = [pscustomobject]@{
    agentRoot = $CaiGouRoot
    caiGouRoot = $CaiGouRoot
    caiGouComposeProject = $CaiGouComposeProject
    procurementAiBaseUrl = $ProcurementAiBaseUrl
    procurementAiBrowserBaseUrl = $ProcurementAiBrowserBaseUrl
    procurementAiWebUrl = $ProcurementAiWebUrl
    procurementAiWebUpstreamUrl = $ProcurementAiWebUpstreamUrl
    procurementAiWebLanUrl = $ProcurementAiWebLanUrl
    agentWebBasePath = $AgentWebBasePath
    lanHost = $ResolvedLanHost
}
$state | ConvertTo-Json | Set-Content -Path (Join-Path $RuntimeDir 'compose_state.json') -Encoding UTF8

$caiGouEnv = @{
    ADMIN_TOKEN = $ProcurementAiAdminToken
    PROCUREMENT_TOKEN = $ProcurementAiAdminToken
    PROCUREMENT_BASE_URL = $ErpBackendBaseUrl
    PROCUREMENT_CALLBACK_QUOTE_PATH = '/api/agent/procurement/quote-results'
    PROCUREMENT_CALLBACK_ACCEPTANCE_PATH = '/api/agent/procurement/order-acceptance'
    PROCUREMENT_CALLBACK_EXCEPTION_PATH = '/api/agent/procurement/exceptions'
    PROCUREMENT_CALLBACK_FOLLOWUP_PATH = '/api/agent/procurement/followups'
    PROCUREMENT_AI_ADMIN_TOKEN = $ProcurementAiAdminToken
    PROCUREMENT_AGENT_CALLBACK_TOKEN = $ProcurementAiAdminToken
}

$erpEnv = @{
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
}

if (-not (Test-PortListening -Port 6379)) {
    Start-BatScript -Name 'management-redis' -ScriptPath (Join-Path $Root '0.redis_start.bat')
}
else {
    Write-Host 'management Redis already listening: 127.0.0.1:6379'
}
Start-CaiGouInfra
Wait-TcpPort -Name 'Agent Redis' -HostName '127.0.0.1' -Port 19379 -TimeoutSec 60
Start-CaiGouApp
if (-not (Test-PortListening -Port 9099)) {
    Start-BatScript -Name 'management-backend' -ScriptPath (Join-Path $Root '1.backend_start.bat') -Environment $erpEnv
}
else {
    Write-Host 'management-system backend already listening: 127.0.0.1:9099'
}
Wait-TcpPort -Name 'management-system backend' -HostName '127.0.0.1' -Port 9099 -TimeoutSec 90
if (-not (Test-PortListening -Port 80)) {
    Start-BatScript -Name 'management-frontend' -ScriptPath (Join-Path $Root '2.frontend_start.bat') -Environment $erpFrontendEnv
}
else {
    Write-Host 'management-system frontend already listening: 127.0.0.1:80'
}
Wait-TcpPort -Name 'management-system frontend' -HostName '127.0.0.1' -Port 80 -TimeoutSec 90

Write-Host ''
Write-Host 'All managed services started.'
Write-Host 'management-system: http://127.0.0.1 or LAN address'
Write-Host "Agent frontend: http://$ResolvedLanHost$AgentWebBasePath"
Write-Host "Agent frontend direct: $ProcurementAiWebLanUrl"
Write-Host "Agent backend LAN: $ProcurementAiBrowserBaseUrl"
