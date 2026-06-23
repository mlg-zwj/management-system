param(
    [int[]]$Ports = @(18080, 9099, 19080, 19081, 15432, 19432, 19433),
    [string]$ComposeProject = $(if ($env:COMPOSE_PROJECT_NAME) { $env:COMPOSE_PROJECT_NAME } else { 'erpsystem-dev' }),
    [string]$ComposeFile = $(Join-Path (Split-Path -Parent $PSScriptRoot) 'docker-compose.dev.yml'),
    [int]$ErpFrontendPort = 18080,
    [int]$ErpBackendPort = 9099,
    [int]$AgentBackendPort = 19080,
    [int]$AgentFrontendPort = 19081,
    [string]$RedisHost = $(if ($env:ERP_REDIS_HOST) { $env:ERP_REDIS_HOST } else { '192.168.3.5' }),
    [int]$RedisPort = $(if ($env:ERP_REDIS_PORT) { [int]$env:ERP_REDIS_PORT } else { 16379 }),
    [switch]$SkipCompose
)

$ErrorActionPreference = 'Continue'
$Root = Split-Path -Parent $PSScriptRoot
$CommandLineCache = @{}

function Format-ShortText {
    param(
        [string]$Text,
        [int]$MaxLength = 180
    )
    if ([string]::IsNullOrWhiteSpace($Text)) {
        return ''
    }
    $singleLine = $Text -replace '\s+', ' '
    if ($singleLine.Length -le $MaxLength) {
        return $singleLine
    }
    return $singleLine.Substring(0, $MaxLength - 3) + '...'
}

function Get-ProcessCommandLine {
    param([int]$ProcessId)
    if ($CommandLineCache.ContainsKey($ProcessId)) {
        return [string]$CommandLineCache[$ProcessId]
    }
    try {
        $process = Get-CimInstance Win32_Process -Filter "ProcessId=$ProcessId" -ErrorAction Stop
        $CommandLineCache[$ProcessId] = [string]$process.CommandLine
        return [string]$CommandLineCache[$ProcessId]
    }
    catch {
        $CommandLineCache[$ProcessId] = ''
        return ''
    }
}

function Test-BelongsToRepo {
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
        if (Test-BelongsToRepo -CommandLine ([string]$process.CommandLine)) {
            return $true
        }
        $currentId = [int]$process.ParentProcessId
    }
    return $false
}

function Get-PortRows {
    param([int[]]$TargetPorts)
    $portSet = @{}
    foreach ($port in $TargetPorts) {
        $portSet[$port] = $true
    }
    $listeners = @(
        Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue |
            Where-Object { $portSet.ContainsKey([int]$_.LocalPort) }
    )
    foreach ($port in $TargetPorts) {
        $connections = @($listeners | Where-Object { [int]$_.LocalPort -eq $port })
        if ($connections.Count -eq 0) {
            [pscustomobject]@{
                Port = $port
                Status = 'free'
                Pid = ''
                Process = ''
                BelongsToRepo = ''
                Command = ''
            }
            continue
        }

        foreach ($connection in $connections) {
            $pidValue = [int]$connection.OwningProcess
            $commandLine = Get-ProcessCommandLine -ProcessId $pidValue
            $processName = ''
            try {
                $processName = (Get-Process -Id $pidValue -ErrorAction Stop).ProcessName
            }
            catch {
                $processName = ''
            }
            [pscustomobject]@{
                Port = $port
                Status = 'listen'
                Pid = $pidValue
                Process = $processName
                BelongsToRepo = Test-ProcessBelongsToRepo -ProcessId $pidValue
                Command = Format-ShortText -Text $commandLine
            }
        }
    }
}

function Test-Http {
    param([string]$Name, [string]$Url)
    try {
        $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 3
        [pscustomobject]@{ Name = $Name; Url = $Url; Status = [string]$response.StatusCode }
    }
    catch {
        [pscustomobject]@{ Name = $Name; Url = $Url; Status = $_.Exception.Message }
    }
}

function Test-TcpPort {
    param([string]$Name, [string]$HostName, [int]$Port)
    try {
        $client = [System.Net.Sockets.TcpClient]::new()
        $task = $client.ConnectAsync($HostName, $Port)
        $connected = $task.Wait(3000) -and $client.Connected
        $client.Dispose()
        [pscustomobject]@{ Name = $Name; Endpoint = "$HostName`:$Port"; Status = $(if ($connected) { 'reachable' } else { 'timeout' }) }
    }
    catch {
        [pscustomobject]@{ Name = $Name; Endpoint = "$HostName`:$Port"; Status = $_.Exception.Message }
    }
}

Write-Host ''
Write-Host 'Ports'
Get-PortRows -TargetPorts $Ports | Format-Table -AutoSize

Write-Host ''
Write-Host 'Docker compose'
if ($SkipCompose) {
    Write-Host 'skipped because shared Docker infrastructure is managed outside this checkout'
}
elseif (Test-Path -LiteralPath $ComposeFile) {
    & docker compose --project-name $ComposeProject -f $ComposeFile ps
}
else {
    Write-Host "compose file not found: $ComposeFile"
}

Write-Host ''
Write-Host 'Shared services'
@(
    (Test-TcpPort -Name 'Shared Redis' -HostName $RedisHost -Port $RedisPort)
) | Format-Table -AutoSize -Wrap

Write-Host ''
Write-Host 'HTTP checks'
@(
    (Test-Http -Name 'ERP frontend' -Url "http://127.0.0.1:$ErpFrontendPort"),
    (Test-Http -Name 'ERP backend docs' -Url "http://127.0.0.1:$ErpBackendPort/docs"),
    (Test-Http -Name 'Agent backend' -Url "http://127.0.0.1:$AgentBackendPort/health"),
    (Test-Http -Name 'Agent frontend' -Url "http://127.0.0.1:$AgentFrontendPort/ai/agent/chat")
) | Format-Table -AutoSize -Wrap
