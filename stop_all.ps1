param(
    [switch]$KeepAgentInfra,
    [switch]$KeepErpComposeInfra,
    [switch]$SkipPortCleanup,
    [int[]]$PortCleanupPorts = @(19080, 19081, 9099, 80)
)

$ErrorActionPreference = 'Continue'

$Root = $PSScriptRoot
$RuntimeDir = Join-Path $Root '.runtime\merged'
$StatePath = Join-Path $RuntimeDir 'compose_state.json'

function Stop-ProcessTree {
    param([int]$ProcessId)
    $children = @()
    try {
        $children = Get-CimInstance Win32_Process -Filter "ParentProcessId=$ProcessId" -ErrorAction SilentlyContinue
    }
    catch {
        $children = @()
    }
    foreach ($child in $children) {
        Stop-ProcessTree -ProcessId ([int]$child.ProcessId)
    }
    try {
        $process = Get-Process -Id $ProcessId -ErrorAction Stop
        Stop-Process -Id $ProcessId -Force -ErrorAction Stop
        Write-Host "stopped pid=$ProcessId name=$($process.ProcessName)"
    }
    catch {
        Write-Host "pid=$ProcessId already stopped"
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

    if (-not $processIds) {
        try {
            $lines = & cmd /c "netstat -ano | findstr LISTENING | findstr :$Port"
            foreach ($line in $lines) {
                if ($line -match '^\s*TCP\s+\S+:(\d+)\s+\S+\s+LISTENING\s+(\d+)\s*$') {
                    if ([int]$matches[1] -eq $Port) {
                        $processIds += [int]$matches[2]
                    }
                }
            }
        }
        catch {
            $processIds = @()
        }
    }

    return $processIds | Where-Object { $_ -gt 0 } | Select-Object -Unique
}

function Stop-ProcessesListeningOnPorts {
    param([int[]]$Ports)
    foreach ($port in $Ports) {
        $processIds = @(Get-ListeningProcessIdsByPort -Port $port)
        if (-not $processIds -or $processIds.Count -eq 0) {
            Write-Host "port=$port no listening process"
            continue
        }
        foreach ($processId in $processIds) {
            Write-Host "stopping port=$port pid=$processId"
            Stop-ProcessTree -ProcessId ([int]$processId)
        }
    }
}

if (Test-Path $RuntimeDir) {
    Get-ChildItem -Path $RuntimeDir -Filter '*.pid.json' | ForEach-Object {
        try {
            $record = Get-Content -Path $_.FullName -Raw | ConvertFrom-Json
            if ($record.pid) {
                Stop-ProcessTree -ProcessId ([int]$record.pid)
            }
            Remove-Item -LiteralPath $_.FullName -Force
        }
        catch {
            Write-Warning "failed to stop process from $($_.FullName): $($_.Exception.Message)"
        }
    }
}

if (-not $SkipPortCleanup) {
    Stop-ProcessesListeningOnPorts -Ports $PortCleanupPorts
}

$state = $null
if (Test-Path $StatePath) {
    try {
        $state = Get-Content -Path $StatePath -Raw | ConvertFrom-Json
    }
    catch {
        $state = $null
    }
}

if (-not $KeepAgentInfra) {
    $defaultAgentRoot = Join-Path (Join-Path $Root 'ruoyi-fastapi-backend') 'agent'
    $agentRoot = $defaultAgentRoot
    if ($state -and $state.agentRoot) {
        $stateAgentRoot = [string]$state.agentRoot
        if (Test-Path (Join-Path $stateAgentRoot 'docker-compose.yml')) {
            $agentRoot = $stateAgentRoot
        }
    }
    $compose = Join-Path $agentRoot 'docker-compose.yml'
    if (Test-Path $compose) {
        Push-Location $agentRoot
        try {
            $composeProject = if ($state -and $state.caiGouComposeProject) {
                [string]$state.caiGouComposeProject
            }
            else {
                'platform1'
            }
            & docker compose --project-name $composeProject -f $compose stop db auth_db redis
        }
        finally {
            Pop-Location
        }
    }
}

if (-not $KeepErpComposeInfra -and $state -and $state.erpDbMode) {
    if ($state.erpDbMode -eq 'mysql-compose') {
        & docker compose -f (Join-Path $Root 'docker-compose.my.yml') stop ruoyi-mysql ruoyi-redis
    }
    elseif ($state.erpDbMode -eq 'postgres-compose') {
        & docker compose -f (Join-Path $Root 'docker-compose.pg.yml') stop ruoyi-pg ruoyi-redis
    }
}

Write-Host 'Managed services stopped.'
