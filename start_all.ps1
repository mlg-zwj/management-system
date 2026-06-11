param(
    [ValidateSet('existing', 'none', 'mysql-compose', 'postgres-compose')]
    [string]$ErpDbMode = $(if ($env:ERP_DB_MODE) { $env:ERP_DB_MODE } else { 'existing' }),
    [string]$CaiGouRoot = $(Join-Path (Join-Path $PSScriptRoot 'ruoyi-fastapi-backend') 'CAI_GOU'),
    [int]$CaiGouBackendPort = 19080,
    [int]$CaiGouFrontendPort = 19081,
    [int]$CaiGouRedisPort = 19379,
    [int]$ErpRedisDatabase = 2,
    [string]$ProcurementAiAdminToken = $(if ($env:PROCUREMENT_AI_ADMIN_TOKEN) { $env:PROCUREMENT_AI_ADMIN_TOKEN } else { 'change-me' }),
    [string]$ProcurementAiHandoffSecret = $(if ($env:PROCUREMENT_AI_HANDOFF_SECRET) { $env:PROCUREMENT_AI_HANDOFF_SECRET } elseif ($env:PROCUREMENT_AI_ADMIN_TOKEN) { $env:PROCUREMENT_AI_ADMIN_TOKEN } else { 'change-me' }),
    [string]$ErpBackendBaseUrl = $(if ($env:PROCUREMENT_AI_CALLBACK_BASE_URL) { $env:PROCUREMENT_AI_CALLBACK_BASE_URL } else { 'http://127.0.0.1:9099' }),
    [string]$CaiGouPublicWebUrl = $(if ($env:VITE_CAIGOU_WEB_URL) { $env:VITE_CAIGOU_WEB_URL } else { '' }),
    [string]$CaiGouWebBasePath = $(if ($env:PROCUREMENT_AI_WEB_BASE_PATH) { $env:PROCUREMENT_AI_WEB_BASE_PATH } else { '' }),
    [switch]$SkipCaiGouMigrations
)

$ErrorActionPreference = 'Stop'

$Root = $PSScriptRoot
$RuntimeDir = Join-Path $Root '.runtime\merged'
$LogDir = Join-Path $RuntimeDir 'logs'
$ProcurementAiBaseUrl = "http://127.0.0.1:$CaiGouBackendPort"
$ProcurementAiWebUrl = "http://127.0.0.1:$CaiGouFrontendPort"
if ([string]::IsNullOrWhiteSpace($CaiGouPublicWebUrl)) {
    $CaiGouPublicWebUrl = $ProcurementAiWebUrl
}

New-Item -ItemType Directory -Force -Path $RuntimeDir, $LogDir | Out-Null

function Normalize-ProcessPathEnv {
    $pathKeys = @([Environment]::GetEnvironmentVariables('Process').Keys | Where-Object { [string]$_ -ieq 'Path' })
    if ($pathKeys.Count -le 1) {
        return
    }

    $pathValue = [Environment]::GetEnvironmentVariable('Path', 'Process')
    if ([string]::IsNullOrWhiteSpace($pathValue)) {
        $pathValue = [Environment]::GetEnvironmentVariable('PATH', 'Process')
    }

    foreach ($key in $pathKeys) {
        [Environment]::SetEnvironmentVariable([string]$key, $null, 'Process')
    }
    [Environment]::SetEnvironmentVariable('Path', $pathValue, 'Process')
}

Normalize-ProcessPathEnv

function Set-ScopedEnv {
    param([hashtable]$Environment)
    $previous = @{}
    foreach ($key in $Environment.Keys) {
        $previous[$key] = [Environment]::GetEnvironmentVariable($key, 'Process')
        [Environment]::SetEnvironmentVariable($key, [string]$Environment[$key], 'Process')
    }
    return $previous
}

function Restore-ScopedEnv {
    param([hashtable]$Previous)
    foreach ($key in $Previous.Keys) {
        [Environment]::SetEnvironmentVariable($key, $Previous[$key], 'Process')
    }
}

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

function Start-LoggedProcess {
    param(
        [string]$Name,
        [string]$FilePath,
        [string[]]$ArgumentList,
        [string]$WorkingDirectory,
        [hashtable]$Environment = @{}
    )
    $stdout = Join-Path $LogDir "$Name.out.log"
    $stderr = Join-Path $LogDir "$Name.err.log"
    $previous = Set-ScopedEnv -Environment $Environment
    try {
        $process = Start-Process `
            -FilePath $FilePath `
            -ArgumentList $ArgumentList `
            -WorkingDirectory $WorkingDirectory `
            -WindowStyle Hidden `
            -PassThru `
            -RedirectStandardOutput $stdout `
            -RedirectStandardError $stderr
    }
    finally {
        Restore-ScopedEnv -Previous $previous
    }
    Save-ProcessRecord -Name $Name -Process $process -WorkingDirectory $WorkingDirectory
    Write-Host "started $Name pid=$($process.Id)"
}

function Invoke-LoggedCommand {
    param(
        [string]$Name,
        [string]$FilePath,
        [string[]]$ArgumentList,
        [string]$WorkingDirectory,
        [hashtable]$Environment = @{}
    )
    $logPath = Join-Path $LogDir "$Name.log"
    $stdout = Join-Path $LogDir "$Name.out.log"
    $stderr = Join-Path $LogDir "$Name.err.log"
    $previous = Set-ScopedEnv -Environment $Environment
    try {
        $process = Start-Process `
            -FilePath $FilePath `
            -ArgumentList $ArgumentList `
            -WorkingDirectory $WorkingDirectory `
            -WindowStyle Hidden `
            -Wait `
            -PassThru `
            -RedirectStandardOutput $stdout `
            -RedirectStandardError $stderr

        $output = @()
        if (Test-Path $stdout) {
            $stdoutLines = Get-Content -Path $stdout -ErrorAction SilentlyContinue
            if ($stdoutLines) {
                $stdoutLines | ForEach-Object { Write-Host $_ }
                $output += $stdoutLines
            }
        }
        if (Test-Path $stderr) {
            $stderrLines = Get-Content -Path $stderr -ErrorAction SilentlyContinue
            if ($stderrLines) {
                $stderrLines | ForEach-Object { Write-Host $_ }
                $output += $stderrLines
            }
        }
        $output | Set-Content -Path $logPath -Encoding UTF8

        if ($process.ExitCode -ne 0) {
            throw "$Name failed with exit code $($process.ExitCode)"
        }
    }
    finally {
        Restore-ScopedEnv -Previous $previous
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
        [int]$TimeoutSec = 30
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
        [hashtable]$Headers = @{},
        [int]$TimeoutSec = 60
    )
    $deadline = (Get-Date).AddSeconds($TimeoutSec)
    do {
        try {
            Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 3 -Headers $Headers | Out-Null
            Write-Host "$Name healthy: $Url"
            return
        }
        catch {
            Start-Sleep -Seconds 2
        }
    } while ((Get-Date) -lt $deadline)
    throw "$Name health check failed: $Url"
}

function Resolve-CaiGouPython {
    $pythonEnv = Get-EnvFileSetting -Directory $CaiGouRoot -Name 'PYTHON_ENV' -Default ''
    if (-not [string]::IsNullOrWhiteSpace($pythonEnv)) {
        $configuredCandidates = @(
            (Join-Path $pythonEnv 'python.exe'),
            (Join-Path $pythonEnv 'Scripts\python.exe')
        )
        foreach ($candidate in $configuredCandidates) {
            if (Test-Path $candidate) {
                Write-Host "CAI_GOU backend uses configured PYTHON_ENV: $pythonEnv"
                return $candidate
            }
        }
        throw "Configured CAI_GOU PYTHON_ENV does not contain python.exe or Scripts\python.exe: $pythonEnv"
    }

    $candidates = @(
        (Join-Path $CaiGouRoot '.venv\Scripts\python.exe'),
        (Join-Path $CaiGouRoot 'venv\Scripts\python.exe'),
        (Join-Path $CaiGouRoot '.runtime\venv\Scripts\python.exe')
    )
    foreach ($candidate in $candidates) {
        if (Test-Path $candidate) {
            return $candidate
        }
    }

    $pyproject = Join-Path $CaiGouRoot 'pyproject.toml'
    if (-not (Test-Path $pyproject)) {
        throw "CAI_GOU pyproject.toml not found: $pyproject"
    }

    Write-Host 'Creating CAI_GOU Python virtual environment with uv sync...'
    Invoke-Uv -Arguments @('sync', '--frozen') -WorkingDirectory $CaiGouRoot

    $python = Join-Path $CaiGouRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path $python)) {
        throw "CAI_GOU Python virtual environment was not created: $python"
    }
    return $python
}

function Get-EnvFileSetting {
    param(
        [string]$Directory,
        [string]$Name,
        [string]$Default = ''
    )
    $processValue = [Environment]::GetEnvironmentVariable($Name, 'Process')
    if (-not [string]::IsNullOrWhiteSpace($processValue)) {
        return $processValue
    }

    foreach ($fileName in @('.env', '.env.dev', '.env.example')) {
        $path = Join-Path $Directory $fileName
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

function Invoke-Uv {
    param(
        [string[]]$Arguments,
        [string]$WorkingDirectory
    )
    $uvCacheDir = Join-Path $Root '.runtime\uv-cache'
    New-Item -ItemType Directory -Force -Path $uvCacheDir | Out-Null
    $previous = Set-ScopedEnv -Environment @{ UV_CACHE_DIR = $uvCacheDir }
    Push-Location $WorkingDirectory
    try {
        & python -m uv @Arguments
        if ($LASTEXITCODE -ne 0) {
            throw "python -m uv $($Arguments -join ' ') failed with exit code $LASTEXITCODE"
        }
    }
    finally {
        Pop-Location
        Restore-ScopedEnv -Previous $previous
    }
}

function Resolve-ErpPython {
    param([string]$BackendDir)
    $pythonEnv = Get-EnvFileSetting -Directory $BackendDir -Name 'PYTHON_ENV' -Default ''
    if (-not [string]::IsNullOrWhiteSpace($pythonEnv)) {
        $configuredCandidates = @(
            (Join-Path $pythonEnv 'python.exe'),
            (Join-Path $pythonEnv 'Scripts\python.exe')
        )
        foreach ($candidate in $configuredCandidates) {
            if (Test-Path $candidate) {
                Write-Host "ERP backend uses configured PYTHON_ENV: $pythonEnv"
                return $candidate
            }
        }
        throw "Configured PYTHON_ENV does not contain python.exe or Scripts\python.exe: $pythonEnv"
    }

    $python = Join-Path $BackendDir '.venv\Scripts\python.exe'
    if (Test-Path $python) {
        return $python
    }

    $requirements = Join-Path $BackendDir 'requirements.txt'
    if (-not (Test-Path $requirements)) {
        throw "ERP backend requirements.txt not found: $requirements"
    }

    Write-Host 'Creating ERP Python virtual environment with uv...'
    Invoke-Uv -Arguments @('venv', '.venv') -WorkingDirectory $BackendDir
    Write-Host 'Installing ERP Python dependencies from requirements.txt...'
    Invoke-Uv -Arguments @('pip', 'install', '--python', $python, '-r', $requirements) -WorkingDirectory $BackendDir

    if (-not (Test-Path $python)) {
        throw "ERP Python virtual environment was not created: $python"
    }
    return $python
}

function Resolve-Npm {
    $candidates = @(
        'C:\Program Files\nodejs\npm.cmd',
        'npm.cmd',
        'npm'
    )
    foreach ($candidate in $candidates) {
        $command = Get-Command $candidate -ErrorAction SilentlyContinue
        if ($command) {
            return $command.Source
        }
        if (Test-Path $candidate) {
            return $candidate
        }
    }
    return 'npm'
}

function Ensure-NpmDependencies {
    param(
        [string]$Name,
        [string]$Directory,
        [string]$NpmPath
    )

    $packageJson = Join-Path $Directory 'package.json'
    if (-not (Test-Path $packageJson)) {
        throw "$Name package.json not found: $packageJson"
    }

    $nodeModules = Join-Path $Directory 'node_modules'
    if (Test-Path $nodeModules) {
        return
    }

    Write-Host "Installing $Name dependencies with npm install..."
    Invoke-LoggedCommand -Name "$Name-npm-install" -FilePath $NpmPath -ArgumentList @('install') -WorkingDirectory $Directory
}

function Start-ErpInfra {
    if ($ErpDbMode -eq 'none') {
        Write-Host 'ERP infra skipped'
        return
    }

    if ($ErpDbMode -eq 'mysql-compose') {
        Invoke-LoggedCommand -Name 'erp-compose-mysql' -FilePath 'docker' -ArgumentList @('compose', '-f', 'docker-compose.my.yml', 'up', '-d', 'ruoyi-mysql', 'ruoyi-redis') -WorkingDirectory $Root
        return
    }

    if ($ErpDbMode -eq 'postgres-compose') {
        Invoke-LoggedCommand -Name 'erp-compose-postgres' -FilePath 'docker' -ArgumentList @('compose', '-f', 'docker-compose.pg.yml', 'up', '-d', 'ruoyi-pg', 'ruoyi-redis') -WorkingDirectory $Root
        return
    }

    Wait-TcpPort -Name 'Shared CAI_GOU Redis for ERP' -HostName '127.0.0.1' -Port $CaiGouRedisPort -TimeoutSec 30
    Write-Host "ERP Redis reuses CAI_GOU Docker Redis on 127.0.0.1:$CaiGouRedisPort db=$ErpRedisDatabase"
}

function Start-CaiGouInfra {
    if (-not (Test-Path $CaiGouRoot)) {
        throw "CAI_GOU root not found: $CaiGouRoot"
    }
    $compose = Join-Path $CaiGouRoot 'docker-compose.yml'
    if (-not (Test-Path $compose)) {
        throw "CAI_GOU docker-compose.yml not found: $compose"
    }
    Invoke-LoggedCommand -Name 'caigou-compose-infra' -FilePath 'docker' -ArgumentList @('compose', '-p', 'cai_gou', '-f', $compose, 'up', '-d', 'db', 'auth_db', 'redis') -WorkingDirectory $CaiGouRoot
}

$state = [pscustomobject]@{
    erpDbMode = $ErpDbMode
    caiGouRoot = $CaiGouRoot
    procurementAiBaseUrl = $ProcurementAiBaseUrl
    procurementAiWebUrl = $ProcurementAiWebUrl
    caiGouPublicWebUrl = $CaiGouPublicWebUrl
    caiGouWebBasePath = $CaiGouWebBasePath
    erpBackendBaseUrl = $ErpBackendBaseUrl
    sharedRedisHost = '127.0.0.1'
    sharedRedisPort = $CaiGouRedisPort
    erpRedisDatabase = $ErpRedisDatabase
}
$state | ConvertTo-Json | Set-Content -Path (Join-Path $RuntimeDir 'compose_state.json') -Encoding UTF8

$erpEnv = @{
    APP_RELOAD = 'false'
    PROCUREMENT_AI_BASE_URL = $ProcurementAiBaseUrl
    PROCUREMENT_AI_ADMIN_TOKEN = $ProcurementAiAdminToken
    PROCUREMENT_AI_HANDOFF_SECRET = $ProcurementAiHandoffSecret
    PROCUREMENT_AI_WEB_URL = $ProcurementAiWebUrl
    PROCUREMENT_AI_WEB_BASE_PATH = $CaiGouWebBasePath
    PROCUREMENT_AGENT_CALLBACK_TOKEN = $ProcurementAiAdminToken
    PROCUREMENT_AI_CALLBACK_BASE_URL = $ErpBackendBaseUrl
    REDIS_HOST = '127.0.0.1'
    REDIS_PORT = $CaiGouRedisPort
    REDIS_DATABASE = $ErpRedisDatabase
}
if ($ErpDbMode -eq 'mysql-compose') {
    $erpEnv['DB_TYPE'] = 'mysql'
    $erpEnv['DB_HOST'] = '127.0.0.1'
    $erpEnv['DB_PORT'] = '13306'
    $erpEnv['DB_USERNAME'] = 'root'
    $erpEnv['DB_PASSWORD'] = 'root'
    $erpEnv['REDIS_HOST'] = '127.0.0.1'
    $erpEnv['REDIS_PORT'] = '16379'
}
elseif ($ErpDbMode -eq 'postgres-compose') {
    $erpEnv['DB_TYPE'] = 'postgresql'
    $erpEnv['DB_HOST'] = '127.0.0.1'
    $erpEnv['DB_PORT'] = '15432'
    $erpEnv['DB_USERNAME'] = 'postgres'
    $erpEnv['DB_PASSWORD'] = 'root'
    $erpEnv['REDIS_HOST'] = '127.0.0.1'
    $erpEnv['REDIS_PORT'] = '16379'
}

$caiGouEnv = @{
    ADMIN_TOKEN = $ProcurementAiAdminToken
    PROCUREMENT_TOKEN = $ProcurementAiAdminToken
    PROCUREMENT_BASE_URL = $ErpBackendBaseUrl
    PROCUREMENT_CALLBACK_QUOTE_PATH = '/api/agent/procurement/quote-results'
    PROCUREMENT_CALLBACK_ACCEPTANCE_PATH = '/api/agent/procurement/order-acceptance'
    PROCUREMENT_CALLBACK_EXCEPTION_PATH = '/api/agent/procurement/exceptions'
    PROCUREMENT_CALLBACK_FOLLOWUP_PATH = '/api/agent/procurement/followups'
    PROCUREMENT_AI_ADMIN_TOKEN = $ProcurementAiAdminToken
    PROCUREMENT_AI_HANDOFF_SECRET = $ProcurementAiHandoffSecret
    PROCUREMENT_AGENT_CALLBACK_TOKEN = $ProcurementAiAdminToken
}

$caiGouFrontendEnv = @{
    NEXT_PUBLIC_API_PORT = $CaiGouBackendPort
    NEXT_PUBLIC_BASE_PATH = $CaiGouWebBasePath
}

$erpFrontendEnv = @{
    VITE_CAIGOU_WEB_URL = $CaiGouPublicWebUrl
}

Start-CaiGouInfra
Start-ErpInfra

$caiPython = Resolve-CaiGouPython
if (-not $SkipCaiGouMigrations) {
    Invoke-LoggedCommand -Name 'caigou-alembic' -FilePath $caiPython -ArgumentList @('-m', 'alembic', 'upgrade', 'head') -WorkingDirectory $CaiGouRoot -Environment $caiGouEnv
}
Start-LoggedProcess -Name 'caigou-backend' -FilePath $caiPython -ArgumentList @('-m', 'uvicorn', 'backend.app.main:app', '--host', '0.0.0.0', '--port', [string]$CaiGouBackendPort) -WorkingDirectory $CaiGouRoot -Environment $caiGouEnv
Wait-Http -Name 'CAI_GOU backend' -Url "$ProcurementAiBaseUrl/health" -TimeoutSec 60

$caiGouFrontendDir = Join-Path $CaiGouRoot 'frontend'
$npm = Resolve-Npm
Ensure-NpmDependencies -Name 'caigou-frontend' -Directory $caiGouFrontendDir -NpmPath $npm
Start-LoggedProcess -Name 'caigou-frontend' -FilePath $npm -ArgumentList @('run', 'dev', '--', '--hostname', '0.0.0.0', '--port', [string]$CaiGouFrontendPort) -WorkingDirectory $caiGouFrontendDir -Environment $caiGouFrontendEnv
Wait-Http -Name 'CAI_GOU frontend' -Url "$ProcurementAiWebUrl/chat" -TimeoutSec 90

$erpBackendDir = Join-Path $Root 'ruoyi-fastapi-backend'
$erpFrontendDir = Join-Path $Root 'ruoyi-fastapi-frontend'
$erpPython = Resolve-ErpPython -BackendDir $erpBackendDir
Start-LoggedProcess -Name 'erp-backend' -FilePath $erpPython -ArgumentList @('app.py', '--env=dev') -WorkingDirectory $erpBackendDir -Environment $erpEnv
Wait-Http -Name 'ERP procurement AI bridge' -Url "$ErpBackendBaseUrl/api/agent/procurement/health" -Headers @{ 'x-admin-token' = $ProcurementAiAdminToken } -TimeoutSec 90

Ensure-NpmDependencies -Name 'erp-frontend' -Directory $erpFrontendDir -NpmPath $npm
Start-LoggedProcess -Name 'erp-frontend' -FilePath $npm -ArgumentList @('run', 'dev') -WorkingDirectory $erpFrontendDir -Environment $erpFrontendEnv

Write-Host ''
Write-Host 'All managed services started.'
Write-Host "ERP backend: $ErpBackendBaseUrl"
Write-Host 'ERP frontend: use the existing frontend dev port shown in .runtime\merged\logs\erp-frontend.out.log'
Write-Host "CAI_GOU backend: $ProcurementAiBaseUrl"
Write-Host "CAI_GOU frontend: $ProcurementAiWebUrl"
Write-Host "Shared Redis: 127.0.0.1:$CaiGouRedisPort, ERP db=$ErpRedisDatabase, CAI_GOU db=0"
Write-Host 'Use .\stop_all.bat by double-click, or .\stop_all.ps1 in PowerShell, to stop only the processes recorded by this script.'
