param(
    [string]$CaiGouRoot = $(Join-Path (Split-Path -Parent $PSScriptRoot) 'CAI_GOU'),
    [int]$CaiGouBackendPort = 19080,
    [int]$CaiGouFrontendPort = 19081,
    [string]$CaiGouComposeProject = $(if ($env:CAIGOU_COMPOSE_PROJECT) { $env:CAIGOU_COMPOSE_PROJECT } else { 'platform1' }),
    [string]$LanHost = $(if ($env:LAN_HOST) { $env:LAN_HOST } else { '' }),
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

    $address = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
        Where-Object {
            $_.IPAddress -notlike '127.*' -and
            $_.IPAddress -notlike '169.254.*' -and
            $_.IPAddress -notlike '172.1[6-9].*' -and
            $_.IPAddress -notlike '172.2[0-9].*' -and
            $_.IPAddress -notlike '172.3[0-1].*' -and
            $_.PrefixOrigin -ne 'WellKnown'
        } |
        Sort-Object InterfaceMetric |
        Select-Object -First 1 -ExpandProperty IPAddress

    if ([string]::IsNullOrWhiteSpace($address)) {
        $address = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
            Where-Object {
                $_.IPAddress -notlike '127.*' -and
                $_.IPAddress -notlike '169.254.*' -and
                $_.PrefixOrigin -ne 'WellKnown'
            } |
            Sort-Object InterfaceMetric |
            Select-Object -First 1 -ExpandProperty IPAddress
    }

    if ([string]::IsNullOrWhiteSpace($address)) {
        return '127.0.0.1'
    }
    return $address
}

$ResolvedLanHost = Resolve-LanHost -ConfiguredHost $LanHost
$ProcurementAiBaseUrl = "http://127.0.0.1:$CaiGouBackendPort"
$ProcurementAiBrowserBaseUrl = "http://$ResolvedLanHost`:$CaiGouBackendPort"
$ProcurementAiWebUrl = "http://$ResolvedLanHost`:$CaiGouFrontendPort"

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
        [string]$ScriptPath
    )
    if (-not (Test-Path $ScriptPath)) {
        throw "$Name script not found: $ScriptPath"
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

function Start-CaiGouInfra {
    $compose = Join-Path $CaiGouRoot 'docker-compose.yml'
    if (-not (Test-Path $compose)) {
        throw "CAI_GOU docker-compose.yml not found: $compose"
    }
    Invoke-CommandChecked `
        -Name 'caigou-compose-infra' `
        -FilePath 'docker' `
        -ArgumentList @('compose', '--project-name', $CaiGouComposeProject, '-f', $compose, 'up', '-d', 'db', 'auth_db', 'redis') `
        -WorkingDirectory $CaiGouRoot
}

function Start-CaiGouApp {
    if ($SkipCaiGouApp) {
        Write-Host 'CAI_GOU app startup skipped.'
        return
    }

    $python = Join-Path $CaiGouRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path $python)) {
        throw "CAI_GOU .venv not found: $python. Please prepare dependencies once with python -m uv sync."
    }

    Invoke-CommandChecked `
        -Name 'caigou-alembic' `
        -FilePath $python `
        -ArgumentList @('-m', 'alembic', 'upgrade', 'head') `
        -WorkingDirectory $CaiGouRoot

    if (-not (Test-PortListening -Port $CaiGouBackendPort)) {
        Start-HiddenProcess `
            -Name 'caigou-backend' `
            -FilePath $python `
            -ArgumentList @('-m', 'uvicorn', 'backend.app.main:app', '--host', '0.0.0.0', '--port', [string]$CaiGouBackendPort) `
            -WorkingDirectory $CaiGouRoot
    }
    Wait-Http -Name 'CAI_GOU backend' -Url "$ProcurementAiBaseUrl/health" -TimeoutSec 60

    $frontendDir = Join-Path $CaiGouRoot 'frontend'
    $nextBin = Join-Path $frontendDir 'node_modules\next\dist\bin\next'
    if (-not (Test-Path $nextBin)) {
        throw "CAI_GOU frontend dependencies not found: $nextBin. Please prepare dependencies once with npm install."
    }
    $node = if (Test-Path 'D:\Nodejs\node.exe') { 'D:\Nodejs\node.exe' } else { 'node.exe' }
    if (-not (Test-PortListening -Port $CaiGouFrontendPort)) {
        Start-HiddenProcess `
            -Name 'caigou-frontend' `
            -FilePath $node `
            -ArgumentList @($nextBin, 'dev', '--hostname', '0.0.0.0', '--port', [string]$CaiGouFrontendPort) `
            -WorkingDirectory $frontendDir `
            -Environment @{ NEXT_PUBLIC_API_BASE = $ProcurementAiBrowserBaseUrl }
    }
    Wait-Http -Name 'CAI_GOU frontend' -Url "http://127.0.0.1:$CaiGouFrontendPort/chat" -TimeoutSec 90
}

$state = [pscustomobject]@{
    caiGouRoot = $CaiGouRoot
    caiGouComposeProject = $CaiGouComposeProject
    procurementAiBaseUrl = $ProcurementAiBaseUrl
    procurementAiBrowserBaseUrl = $ProcurementAiBrowserBaseUrl
    procurementAiWebUrl = $ProcurementAiWebUrl
    lanHost = $ResolvedLanHost
}
$state | ConvertTo-Json | Set-Content -Path (Join-Path $RuntimeDir 'compose_state.json') -Encoding UTF8

Start-BatScript -Name 'management-redis' -ScriptPath (Join-Path $Root '0.redis_start.bat')
Start-CaiGouInfra
Wait-TcpPort -Name 'CAI_GOU Redis' -HostName '127.0.0.1' -Port 19379 -TimeoutSec 60
Start-CaiGouApp
Start-BatScript -Name 'management-backend' -ScriptPath (Join-Path $Root '1.backend_start.bat')
Wait-TcpPort -Name 'management-system backend' -HostName '127.0.0.1' -Port 9099 -TimeoutSec 90
Start-BatScript -Name 'management-frontend' -ScriptPath (Join-Path $Root '2.frontend_start.bat')
Wait-TcpPort -Name 'management-system frontend' -HostName '127.0.0.1' -Port 80 -TimeoutSec 90

Write-Host ''
Write-Host 'All managed services started.'
Write-Host 'management-system: http://127.0.0.1 or LAN address'
Write-Host "CAI_GOU frontend: $ProcurementAiWebUrl"
Write-Host "CAI_GOU backend LAN: $ProcurementAiBrowserBaseUrl"
