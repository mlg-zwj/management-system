param(
    [switch]$KeepDevInfra,
    [switch]$KeepAgentInfra,
    [switch]$KeepErpComposeInfra,
    [switch]$SkipPortCleanup,
    [int[]]$PortCleanupPorts = @(19080, 19081, 9099, 18080),
    [string]$ComposeProject = $(if ($env:COMPOSE_PROJECT_NAME) { $env:COMPOSE_PROJECT_NAME } else { 'erpsystem-dev' })
)

$ErrorActionPreference = 'Continue'

$Root = $PSScriptRoot
$RuntimeDir = Join-Path $Root '.runtime\merged'
$StatePath = Join-Path $RuntimeDir 'compose_state.json'
$ComposeFile = Join-Path $Root 'docker-compose.dev.yml'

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

function Stop-ManagedProcessTree {
    param([int]$ProcessId, [string]$WorkingDirectory = '')
    $commandLine = Get-ProcessCommandLine -ProcessId $ProcessId
    $belongsToRepo = (Test-ProcessBelongsToRepo -ProcessId $ProcessId) -or (
        -not [string]::IsNullOrWhiteSpace($WorkingDirectory) -and
        $WorkingDirectory.ToLowerInvariant().StartsWith($Root.ToLowerInvariant())
    )

    if (-not $belongsToRepo) {
        Write-Warning "skip pid=$ProcessId because it does not belong to this repo: $commandLine"
        return
    }

    Stop-ProcessTree -ProcessId $ProcessId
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

function Stop-ProcessesListeningOnPorts {
    param([int[]]$Ports)
    foreach ($port in $Ports) {
        $processIds = @(Get-ListeningProcessIdsByPort -Port $port)
        if (-not $processIds -or $processIds.Count -eq 0) {
            Write-Host "port=$port no listening process"
            continue
        }
        foreach ($processId in $processIds) {
            $commandLine = Get-ProcessCommandLine -ProcessId $processId
            if (Test-ProcessBelongsToRepo -ProcessId $processId) {
                Write-Host "stopping port=$port pid=$processId"
                Stop-ProcessTree -ProcessId ([int]$processId)
            }
            elseif ([string]::IsNullOrWhiteSpace($commandLine)) {
                Write-Warning "stopping port=$port pid=$processId because command line is unavailable on a managed app port"
                Stop-ProcessTree -ProcessId ([int]$processId)
            }
            else {
                Write-Warning "skip port=$port pid=$processId because it does not belong to this repo: $commandLine"
            }
        }
    }
}

if (Test-Path $RuntimeDir) {
    Get-ChildItem -Path $RuntimeDir -Filter '*.pid.json' | ForEach-Object {
        try {
            $record = Get-Content -Path $_.FullName -Raw | ConvertFrom-Json
            if ($record.pid) {
                Stop-ManagedProcessTree -ProcessId ([int]$record.pid) -WorkingDirectory ([string]$record.workingDirectory)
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

if ($state -and $state.devComposeProject) {
    $ComposeProject = [string]$state.devComposeProject
}

$useSharedDevInfra = $false
if ($state -and $null -ne $state.useSharedDevInfra) {
    $useSharedDevInfra = [bool]$state.useSharedDevInfra
}

$startDevInfra = $true
if ($state -and $null -ne $state.startDevInfra) {
    $startDevInfra = [bool]$state.startDevInfra
}

if (-not $startDevInfra) {
    Write-Host 'Docker infrastructure was not started by this checkout; skipping Docker stop.'
}
elseif ($useSharedDevInfra) {
    Write-Host 'Shared Docker infrastructure is not stopped by this checkout.'
}
elseif (-not $KeepDevInfra -and -not $KeepErpComposeInfra -and (Test-Path $ComposeFile)) {
    & docker compose --project-name $ComposeProject -f $ComposeFile stop postgres redis
}

if (-not $KeepAgentInfra) {
    Write-Host 'Agent now uses the root dev PostgreSQL/Redis by default; no legacy Agent infra is stopped unless managed by the root compose state.'
}

Write-Host 'Managed services stopped.'
