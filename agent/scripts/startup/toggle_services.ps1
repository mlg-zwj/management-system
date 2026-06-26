param(
  [ValidateSet("toggle", "start", "stop", "status")]
  [string]$Action = "toggle"
)

$ErrorActionPreference = "Stop"

$ProjectDir = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$RepoRoot = (Resolve-Path (Join-Path $ProjectDir "..")).Path
$RuntimeDir = Join-Path $ProjectDir ".runtime"
$LogDir = Join-Path $ProjectDir "logs"
$BackendPidFile = Join-Path $RuntimeDir "backend.pid"
$FrontendPidFile = Join-Path $RuntimeDir "frontend.pid"
$BackendOutLog = Join-Path $LogDir "backend.out.log"
$BackendErrLog = Join-Path $LogDir "backend.err.log"
$FrontendOutLog = Join-Path $LogDir "frontend.out.log"
$FrontendErrLog = Join-Path $LogDir "frontend.err.log"
$CacheCleanupLog = Join-Path $LogDir "cache_cleanup.log"

function Get-ProjectSetting([string]$Name, [string]$Default) {
  $processValue = [Environment]::GetEnvironmentVariable($Name, "Process")
  if (-not [string]::IsNullOrWhiteSpace($processValue)) {
    return $processValue
  }

  foreach ($fileName in @(".env", ".env.example")) {
    $path = Join-Path $ProjectDir $fileName
    if (-not (Test-Path $path)) {
      continue
    }
    $line = Get-Content -LiteralPath $path -ErrorAction SilentlyContinue |
      Where-Object { $_ -match "^\s*$([regex]::Escape($Name))\s*=" } |
      Select-Object -Last 1
    if (-not $line) {
      continue
    }
    $parts = $line -split "=", 2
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

function Get-ProjectIntSetting([string]$Name, [int]$Default) {
  $value = Get-ProjectSetting $Name ([string]$Default)
  $parsed = 0
  if ([int]::TryParse($value, [ref]$parsed)) {
    return $parsed
  }
  return $Default
}

$RootComposeFile = Join-Path $RepoRoot "docker-compose.dev.yml"
$AgentComposeFile = Join-Path $ProjectDir "docker-compose.yml"
$UseRootCompose = Test-Path $RootComposeFile
$AgentComposeProject = Get-ProjectSetting "COMPOSE_PROJECT_NAME" "agent"
$RootComposeProject = if ($env:ERP_DEV_COMPOSE_PROJECT) { $env:ERP_DEV_COMPOSE_PROJECT } else { "erpsystem-dev" }
$ComposeProject = if ($UseRootCompose) { $RootComposeProject } else { $AgentComposeProject }
$BackendPort = Get-ProjectIntSetting "AGENT_BACKEND_PORT" 19080
$FrontendPort = Get-ProjectIntSetting "AGENT_FRONTEND_PORT" 19081
$PostgresPort = if ($UseRootCompose) { Get-ProjectIntSetting "ERP_DEV_POSTGRES_PORT" 15432 } else { Get-ProjectIntSetting "AGENT_DB_PORT" 19432 }
$AuthPostgresPort = if ($UseRootCompose) { $PostgresPort } else { Get-ProjectIntSetting "AGENT_AUTH_DB_PORT" 19433 }
$RedisHost = if ($UseRootCompose) { Get-ProjectSetting "ERP_REDIS_HOST" "192.168.3.5" } else { Get-ProjectSetting "AGENT_REDIS_HOST" (Get-ProjectSetting "ERP_REDIS_HOST" "192.168.3.5") }
$RedisPort = if ($UseRootCompose) { Get-ProjectIntSetting "ERP_REDIS_PORT" 16379 } else { Get-ProjectIntSetting "AGENT_REDIS_PORT" 16379 }
$RedisUrl = Get-ProjectSetting "REDIS_URL" "redis://$RedisHost`:$RedisPort/0"
$ComposeFile = if ($UseRootCompose) { $RootComposeFile } else { $AgentComposeFile }
$PostgresService = if ($UseRootCompose) { "postgres" } else { "db" }
$AuthPostgresService = if ($UseRootCompose) { "" } else { "auth_db" }
$RedisService = "redis"
$FrontendBasePath = Get-ProjectSetting "NEXT_PUBLIC_BASE_PATH" "/ai/agent"
$LanAddress = (
  Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
    Where-Object {
      $_.IPAddress -notlike "127.*" -and
      $_.IPAddress -notlike "169.254.*" -and
      $_.PrefixOrigin -ne "WellKnown"
    } |
    Sort-Object InterfaceMetric |
    Select-Object -First 1 -ExpandProperty IPAddress
)
if ([string]::IsNullOrWhiteSpace($LanAddress)) {
  $LanAddress = "127.0.0.1"
}

New-Item -ItemType Directory -Path $RuntimeDir, $LogDir -Force | Out-Null
Set-Location $ProjectDir

function Write-Info([string]$Message) {
  Write-Host "[Agent] $Message"
}

function Get-PortOwner([int]$Port) {
  $owner = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
    Select-Object -First 1
  if ($null -ne $owner) {
    return $owner
  }

  $netstat = Join-Path $env:WINDIR "System32\netstat.exe"
  if (-not (Test-Path $netstat)) {
    $netstatCommand = Get-Command netstat -ErrorAction SilentlyContinue
    if ($null -eq $netstatCommand) {
      return $null
    }
    $netstat = $netstatCommand.Source
  }
  $lines = & $netstat -ano 2>$null
  foreach ($line in $lines) {
    if ($line -match "^\s*TCP\s+\S+:$Port\s+\S+\s+LISTENING\s+(\d+)\s*$") {
      return [pscustomobject]@{
        LocalPort = $Port
        OwningProcess = [int]$Matches[1]
      }
    }
  }
  return $null
}

function Get-ProcessCommandLine([int]$ProcessId) {
  if ($ProcessId -le 0) {
    return ""
  }
  $process = Get-CimInstance Win32_Process -Filter "ProcessId=$ProcessId" -ErrorAction SilentlyContinue
  if ($null -eq $process) {
    return ""
  }
  return [string]$process.CommandLine
}

function Get-PidFileProcessId([string]$PidFile) {
  if (-not (Test-Path $PidFile)) {
    return 0
  }
  $pidText = (Get-Content -LiteralPath $PidFile -ErrorAction SilentlyContinue | Select-Object -First 1)
  if (-not $pidText) {
    return 0
  }
  $processId = 0
  if (-not [int]::TryParse($pidText, [ref]$processId)) {
    return 0
  }
  return $processId
}

function Test-ProcessDescendsFrom([int]$ProcessId, [int]$AncestorProcessId) {
  if ($ProcessId -le 0 -or $AncestorProcessId -le 0) {
    return $false
  }

  $current = Get-CimInstance Win32_Process -Filter "ProcessId=$ProcessId" -ErrorAction SilentlyContinue
  $visited = @{}
  while ($null -ne $current -and $current.ParentProcessId -gt 0) {
    $parentId = [int]$current.ParentProcessId
    if ($parentId -eq $AncestorProcessId) {
      return $true
    }
    if ($visited.ContainsKey($parentId)) {
      return $false
    }
    $visited[$parentId] = $true
    $current = Get-CimInstance Win32_Process -Filter "ProcessId=$parentId" -ErrorAction SilentlyContinue
  }
  return $false
}

function Test-ProjectProcess([int]$ProcessId) {
  foreach ($pidFile in @($BackendPidFile, $FrontendPidFile)) {
    $pidFileProcessId = Get-PidFileProcessId $pidFile
    if ($pidFileProcessId -eq $ProcessId) {
      return $true
    }
    if (Test-ProcessDescendsFrom $ProcessId $pidFileProcessId) {
      return $true
    }
  }

  $commandLine = Get-ProcessCommandLine $ProcessId
  if ($commandLine -like "*$ProjectDir*") {
    return $true
  }
  if ($commandLine -like "*backend.app.main:app*" -and $commandLine -like "*$BackendPort*") {
    return $true
  }
  return $false
}

function Test-PidFileRunning([string]$PidFile) {
  $processId = Get-PidFileProcessId $PidFile
  if ($processId -le 0) {
    return $false
  }
  return $null -ne (Get-Process -Id $processId -ErrorAction SilentlyContinue)
}

function Test-ProjectPortRunning([int]$Port, [string]$PidFile = "") {
  $owner = Get-PortOwner $Port
  if ($null -eq $owner) {
    return $false
  }
  if (Test-ProjectProcess ([int]$owner.OwningProcess)) {
    return $true
  }

  if (-not [string]::IsNullOrWhiteSpace($PidFile)) {
    $pidFileProcessId = Get-PidFileProcessId $PidFile
    if ($pidFileProcessId -gt 0 -and $null -ne (Get-Process -Id $pidFileProcessId -ErrorAction SilentlyContinue)) {
      return Test-ProjectProcess $pidFileProcessId
    }
  }

  return $false
}

function Stop-ProcessTree([int]$ProcessId) {
  $children = @()
  try {
    $children = Get-CimInstance Win32_Process -Filter "ParentProcessId=$ProcessId" -ErrorAction SilentlyContinue
  } catch {
    $children = @()
  }

  foreach ($child in $children) {
    Stop-ProcessTree ([int]$child.ProcessId)
  }

  try {
    Stop-Process -Id $ProcessId -Force -ErrorAction Stop
  } catch {
  }
}

function Get-LogTail([string]$Path, [int]$Lines = 30) {
  if (-not (Test-Path $Path)) {
    return ""
  }
  return ((Get-Content -LiteralPath $Path -Tail $Lines -ErrorAction SilentlyContinue) -join "`n").Trim()
}

function Clear-LogFiles([string[]]$Paths) {
  foreach ($path in $Paths) {
    if (Test-Path $path) {
      Clear-Content -LiteralPath $path -ErrorAction SilentlyContinue
    }
  }
}

function Test-HttpOk([string]$Url, [int]$TimeoutSeconds = 5) {
  try {
    $response = Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec $TimeoutSeconds
    return [int]$response.StatusCode -ge 200 -and [int]$response.StatusCode -lt 400
  } catch {
    return $false
  }
}

function Test-FrontendApiProxyHealthy([int]$Port, [string]$BasePath) {
  $normalizedBasePath = $BasePath.Trim().TrimEnd("/")
  $apiPath = if ([string]::IsNullOrWhiteSpace($normalizedBasePath)) {
    "/api/procurement-agent/sessions/role-queue/purchase_user"
  } else {
    "$normalizedBasePath/api/procurement-agent/sessions/role-queue/purchase_user"
  }
  $url = "http://127.0.0.1:$Port$apiPath"
  try {
    $response = Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 5
    $contentType = [string]$response.Headers["Content-Type"]
    return [int]$response.StatusCode -ge 200 -and [int]$response.StatusCode -lt 400 -and $contentType.ToLowerInvariant().Contains("application/json")
  } catch {
    $webResponse = $_.Exception.Response
    if ($null -eq $webResponse) {
      return $false
    }
    $statusCode = [int]$webResponse.StatusCode
    $contentType = [string]$webResponse.Headers["Content-Type"]
    if ([string]::IsNullOrWhiteSpace($contentType) -and $webResponse.ContentType) {
      $contentType = [string]$webResponse.ContentType
    }
    return ($statusCode -in @(401, 403) -and $contentType.ToLowerInvariant().Contains("application/json"))
  }
}

function Test-FrontendHealthy([int]$Port, [string]$BasePath) {
  $normalizedBasePath = $BasePath.Trim().TrimEnd("/")
  $frontendPath = if ([string]::IsNullOrWhiteSpace($normalizedBasePath)) {
    "/chat"
  } else {
    "$normalizedBasePath/chat"
  }
  $frontendUrl = "http://127.0.0.1:$Port$frontendPath"
  return (Test-HttpOk $frontendUrl) -and (Test-FrontendApiProxyHealthy $Port $BasePath)
}

function Wait-FrontendHealthy([int]$Port, [string]$BasePath, [int]$TimeoutSeconds = 60) {
  Write-Info "Waiting for frontend app and API proxy on port $Port..."
  $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
  while ((Get-Date) -lt $deadline) {
    if (Test-FrontendHealthy $Port $BasePath) {
      Write-Info "Frontend app and API proxy are ready on http://127.0.0.1:$Port$BasePath"
      return
    }
    Start-Sleep -Seconds 2
  }
  throw "Frontend health check failed: chat page or /api/procurement-agent proxy is unhealthy."
}

function Clear-FrontendDevCache {
  $frontendRoot = (Resolve-Path (Join-Path $ProjectDir "frontend")).Path
  $cacheDir = Join-Path $frontendRoot ".next\dev"
  if (-not (Test-Path $cacheDir)) {
    return
  }
  $resolvedCache = (Resolve-Path $cacheDir).Path
  if (-not $resolvedCache.StartsWith($frontendRoot, [StringComparison]::OrdinalIgnoreCase)) {
    throw "Refusing to clear frontend cache outside project frontend: $resolvedCache"
  }
  Write-Info "Clearing Next dev cache: $cacheDir"
  Remove-Item -LiteralPath $cacheDir -Recurse -Force -ErrorAction SilentlyContinue
}

function Wait-ProjectPortReady(
  [int]$Port,
  [string]$Name,
  [string]$PidFile,
  [string]$ErrLog,
  [int]$TimeoutSeconds = 45
) {
  Write-Info "Waiting for $Name on port $Port..."
  $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
  while ((Get-Date) -lt $deadline) {
    $owner = Get-PortOwner $Port
    if ($null -ne $owner -and (Test-ProjectProcess ([int]$owner.OwningProcess))) {
      Set-Content -LiteralPath $PidFile -Value ([int]$owner.OwningProcess)
      Write-Info "$Name is ready on http://127.0.0.1:$Port"
      if ($LanAddress -ne "127.0.0.1") {
        Write-Info "$Name LAN URL http://$LanAddress`:$Port"
      }
      return
    }

    $processId = Get-PidFileProcessId $PidFile
    if ($null -ne $owner -and $processId -gt 0 -and $null -ne (Get-Process -Id $processId -ErrorAction SilentlyContinue)) {
      Write-Info "$Name is ready on http://127.0.0.1:$Port"
      if ($LanAddress -ne "127.0.0.1") {
        Write-Info "$Name LAN URL http://$LanAddress`:$Port"
      }
      return
    }

    if ($processId -gt 0 -and $null -eq (Get-Process -Id $processId -ErrorAction SilentlyContinue)) {
      break
    }
    Start-Sleep -Seconds 1
  }

  $tail = Get-LogTail $ErrLog
  if ($tail) {
    throw @"
[启动失败] $Name 没有在 $TimeoutSeconds 秒内监听端口 $Port。
请查看日志：$ErrLog

最近错误：
$tail
"@
  }

  throw "[启动失败] $Name 没有在 $TimeoutSeconds 秒内监听端口 $Port。请查看日志：$ErrLog"
}

function Invoke-DatabaseMigrations([string]$Python) {
  Write-Info "Applying database migrations..."
  $exitCode = 1
  $previousErrorActionPreference = $ErrorActionPreference
  $ErrorActionPreference = "Continue"
  try {
    & $Python -m alembic upgrade head 1>> $BackendOutLog 2>> $BackendErrLog
    $exitCode = $LASTEXITCODE
  } finally {
    $ErrorActionPreference = $previousErrorActionPreference
  }
  if ($exitCode -ne 0) {
    $tail = Get-LogTail $BackendErrLog
    throw @"
[启动失败] 数据库迁移失败，后端未启动。
请查看日志：$BackendErrLog

最近错误：
$tail
"@
  }
}

function Invoke-StartupCacheCleanup([string]$Python) {
  $cleanupScript = Join-Path $ProjectDir "scripts\startup\clear_cache.py"
  if (-not (Test-Path $cleanupScript)) {
    return
  }

  Write-Info "Clearing startup caches..."
  if (Test-Path $CacheCleanupLog) {
    Clear-Content -LiteralPath $CacheCleanupLog -ErrorAction SilentlyContinue
  }

  $previousErrorActionPreference = $ErrorActionPreference
  $ErrorActionPreference = "Continue"
  try {
    & $Python $cleanupScript "--project-dir" $ProjectDir 1> $CacheCleanupLog 2>&1
    $exitCode = $LASTEXITCODE
  } finally {
    $ErrorActionPreference = $previousErrorActionPreference
  }

  if ($exitCode -ne 0) {
    Write-Info "Startup cache cleanup failed; continuing startup. See $CacheCleanupLog"
    return
  }
  Write-Info "Startup caches cleared. Log: $CacheCleanupLog"
}

function Assert-PortFreeOrProjectOwned([int]$Port, [string]$Name) {
  $owner = Get-PortOwner $Port
  if ($null -eq $owner) {
    return
  }
  $processId = [int]$owner.OwningProcess
  if (Test-ProjectProcess $processId) {
    return
  }
  $commandLine = Get-ProcessCommandLine $processId
  throw "$Name port $Port is already used by another process. PID=$processId Command=$commandLine"
}

function Invoke-DockerRaw([string[]]$Arguments) {
  $docker = Get-Command docker -ErrorAction SilentlyContinue
  if ($null -eq $docker) {
    throw "[启动失败] 未找到 Docker 命令。请先安装并启动 Docker Desktop。"
  }

  $previousErrorActionPreference = $ErrorActionPreference
  $ErrorActionPreference = "Continue"
  try {
    $output = & docker @Arguments 2>&1
    $exitCode = $LASTEXITCODE
  } finally {
    $ErrorActionPreference = $previousErrorActionPreference
  }
  return [pscustomobject]@{
    ExitCode = $exitCode
    Output = @($output)
  }
}

function Set-ProcessEnvironmentValue([string]$Name, [string]$Value) {
  Set-Item -Path "Env:$Name" -Value $Value
  [Environment]::SetEnvironmentVariable($Name, $Value, "Process")
}

function Invoke-WithProcessEnvironment([hashtable]$Environment, [scriptblock]$ScriptBlock) {
  $previousValues = @{}
  foreach ($key in $Environment.Keys) {
    $previousValues[$key] = [Environment]::GetEnvironmentVariable([string]$key, "Process")
    Set-ProcessEnvironmentValue ([string]$key) ([string]$Environment[$key])
  }

  try {
    & $ScriptBlock
  } finally {
    foreach ($key in $previousValues.Keys) {
      if ($null -eq $previousValues[$key]) {
        Remove-Item -Path "Env:$key" -ErrorAction SilentlyContinue
        [Environment]::SetEnvironmentVariable([string]$key, $null, "Process")
      } else {
        Set-ProcessEnvironmentValue ([string]$key) ([string]$previousValues[$key])
      }
    }
  }
}

function Assert-DockerReady {
  $result = Invoke-DockerRaw @("info", "--format", "{{.ServerVersion}}")
  if ($result.ExitCode -ne 0) {
    $detail = ($result.Output -join "`n").Trim()
    throw @"
[启动失败] Docker Desktop 还没有就绪，基础服务无法启动。
请先打开 Docker Desktop 后重新启动。

Docker 返回：
$detail
"@
  }
}

function Invoke-Compose([string[]]$Arguments) {
  Assert-DockerReady
  $composeEnvironment = if ($UseRootCompose) {
    @{
      COMPOSE_PROJECT_NAME = $ComposeProject
      ERP_DEV_POSTGRES_PORT = [string]$PostgresPort
      ERP_DEV_REDIS_PORT = [string]$RedisPort
    }
  } else {
    @{
      COMPOSE_PROJECT_NAME = $ComposeProject
      AGENT_DB_PORT = [string]$PostgresPort
      AGENT_AUTH_DB_PORT = [string]$AuthPostgresPort
      AGENT_REDIS_PORT = [string]$RedisPort
    }
  }
  $result = $null
  Invoke-WithProcessEnvironment $composeEnvironment {
    $script:__composeResult = Invoke-DockerRaw (@("compose", "--project-name", $ComposeProject, "--file", $ComposeFile) + $Arguments)
  }
  $result = $script:__composeResult
  Remove-Variable -Name "__composeResult" -Scope Script -ErrorAction SilentlyContinue
  if ($result.ExitCode -ne 0) {
    $detail = ($result.Output -join "`n").Trim()
    throw @"
[启动失败] Docker Compose 执行失败：$($Arguments -join ' ')
请确认 Docker Desktop 已启动，并检查端口 $PostgresPort/$AuthPostgresPort/$RedisPort 是否被占用。

Docker 返回：
$detail
"@
  }
}

function Get-ComposePublishedPorts([string]$Service, [int]$ContainerPort) {
  try {
    Assert-DockerReady
  } catch {
    return @()
  }
  $result = Invoke-DockerRaw @("compose", "--project-name", $ComposeProject, "--file", $ComposeFile, "port", $Service, "$ContainerPort")
  if ($result.ExitCode -ne 0 -or -not $result.Output) {
    return @()
  }
  $ports = @()
  foreach ($line in $result.Output) {
    if ($line -match ":(\d+)$") {
      $ports += [int]$Matches[1]
    }
  }
  return $ports
}

function Test-ComposeServicePublishesPort([string]$Service, [int]$ContainerPort, [int]$HostPort) {
  $ports = Get-ComposePublishedPorts $Service $ContainerPort
  return $null -ne ($ports | Where-Object { $_ -eq $HostPort } | Select-Object -First 1)
}

function Assert-InfraPortFreeOrCurrentCompose([int]$Port, [string]$Name, [string]$Service) {
  $owner = Get-PortOwner $Port
  if ($null -eq $owner) {
    return
  }
  $containerPort = 6379
  if ($Service -in @("db", "auth_db", "postgres")) {
    $containerPort = 5432
  }
  if (Test-ComposeServicePublishesPort $Service $containerPort $Port) {
    return
  }
  $processId = [int]$owner.OwningProcess
  if (Test-ProjectProcess $processId) {
    return
  }
  $commandLine = Get-ProcessCommandLine $processId
  throw "$Name port $Port is already used by another process. PID=$processId Command=$commandLine"
}

function Ensure-EnvFile {
  $envFile = Join-Path $ProjectDir ".env"
  $example = Join-Path $ProjectDir ".env.example"
  if (-not (Test-Path $envFile)) {
    Copy-Item -LiteralPath $example -Destination $envFile
    Write-Info "Created .env from .env.example"
  }
}

function Initialize-AgentRuntimeEnvironment {
  $dbUser = Get-ProjectSetting "AGENT_DB_USER" "agent"
  $dbPassword = Get-ProjectSetting "AGENT_DB_PASSWORD" "agent"
  $dbName = Get-ProjectSetting "AGENT_DB_NAME" "agent"
  $authDbUser = Get-ProjectSetting "AGENT_AUTH_DB_USER" "agent_auth"
  $authDbPassword = Get-ProjectSetting "AGENT_AUTH_DB_PASSWORD" "agent_auth"
  $authDbName = Get-ProjectSetting "AGENT_AUTH_DB_NAME" "agent_auth"

  Set-ProcessEnvironmentValue "DATABASE_URL" "postgresql+asyncpg://$dbUser`:$dbPassword@127.0.0.1:$PostgresPort/$dbName"
  Set-ProcessEnvironmentValue "AUTH_DATABASE_URL" "postgresql+asyncpg://$authDbUser`:$authDbPassword@127.0.0.1:$AuthPostgresPort/$authDbName"
  Set-ProcessEnvironmentValue "REDIS_URL" $RedisUrl
  Set-ProcessEnvironmentValue "COMPOSE_PROJECT_NAME" $ComposeProject

  if ($UseRootCompose) {
    Set-ProcessEnvironmentValue "ERP_DEV_POSTGRES_PORT" ([string]$PostgresPort)
    Set-ProcessEnvironmentValue "ERP_REDIS_HOST" $RedisHost
    Set-ProcessEnvironmentValue "ERP_REDIS_PORT" ([string]$RedisPort)
    Write-Info "Using shared ERP Docker infra project '$ComposeProject' on PostgreSQL $PostgresPort / Redis $RedisHost`:$RedisPort"
  } else {
    Set-ProcessEnvironmentValue "AGENT_DB_PORT" ([string]$PostgresPort)
    Set-ProcessEnvironmentValue "AGENT_AUTH_DB_PORT" ([string]$AuthPostgresPort)
    Set-ProcessEnvironmentValue "AGENT_REDIS_PORT" ([string]$RedisPort)
    Set-ProcessEnvironmentValue "AGENT_REDIS_HOST" $RedisHost
    Write-Info "Using Agent Docker infra project '$ComposeProject' on PostgreSQL $PostgresPort / Auth PostgreSQL $AuthPostgresPort / shared Redis $RedisHost`:$RedisPort"
  }
}

function Get-CondaEnvPythonPath {
  param([string]$EnvName)

  if ([string]::IsNullOrWhiteSpace($EnvName)) {
    return $null
  }

  $roots = @()
  if (-not [string]::IsNullOrWhiteSpace($env:CONDA_ENVS_PATH)) {
    $roots += $env:CONDA_ENVS_PATH -split ';' | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }
  }
  if (-not [string]::IsNullOrWhiteSpace($env:CONDA_PREFIX)) {
    $condaRoot = Split-Path -Parent $env:CONDA_PREFIX
    if ((Split-Path -Leaf $condaRoot) -eq 'envs') {
      $roots += $condaRoot
    }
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

function Resolve-BootstrapPython {
  $pythonEnv = Get-ProjectSetting "PYTHON_ENV" ""
  if (-not [string]::IsNullOrWhiteSpace($pythonEnv)) {
    foreach ($candidate in @(
        (Join-Path $pythonEnv "python.exe"),
        (Join-Path $pythonEnv "Scripts\python.exe")
      )) {
      if (Test-Path $candidate) {
        Write-Info "Using PYTHON_ENV bootstrap Python: $candidate"
        return $candidate
      }
    }
    throw "Configured PYTHON_ENV does not contain python.exe: $pythonEnv"
  }

  $condaEnv = Get-ProjectSetting "CONDA_ENV" "rljqlc"
  $condaPython = Get-CondaEnvPythonPath -EnvName $condaEnv
  if (-not [string]::IsNullOrWhiteSpace($condaPython)) {
    Write-Info "Using conda bootstrap Python ($condaEnv): $condaPython"
    return $condaPython
  }

  $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
  if ($null -ne $pythonCommand -and (Test-Path $pythonCommand.Source)) {
    Write-Info "Using PATH bootstrap Python: $($pythonCommand.Source)"
    return $pythonCommand.Source
  }

  throw @"
Python not found. Configure one of:
  1. CONDA_ENV=rljqlc in .env
  2. PYTHON_ENV=C:\path\to\conda\envs\rljqlc in .env
  3. Add python to PATH
"@
}

function Ensure-UvAvailable {
  param([string]$BootstrapPython)

  & $BootstrapPython -m uv --version >$null 2>&1
  if ($LASTEXITCODE -eq 0) {
    return
  }

  Write-Info "Python module 'uv' not found; installing uv with pip..."
  & $BootstrapPython -m pip --version >$null 2>&1
  if ($LASTEXITCODE -ne 0) {
    & $BootstrapPython -m ensurepip --upgrade
    if ($LASTEXITCODE -ne 0) {
      throw "python -m ensurepip failed"
    }
  }

  & $BootstrapPython -m pip install --upgrade uv
  if ($LASTEXITCODE -ne 0) {
    throw "python -m pip install --upgrade uv failed"
  }

  & $BootstrapPython -m uv --version >$null 2>&1
  if ($LASTEXITCODE -ne 0) {
    throw "uv installed but python -m uv is still unavailable"
  }
}

function Ensure-PythonEnv {
  $venvPython = Join-Path $ProjectDir ".venv\Scripts\python.exe"
  if (Test-Path $venvPython) {
    Write-Info "Using project virtual environment: $venvPython"
    return $venvPython
  }

  $bootstrapPython = Resolve-BootstrapPython
  Ensure-UvAvailable -BootstrapPython $bootstrapPython
  Write-Info "Creating Python virtual environment with uv sync --frozen..."
  & $bootstrapPython -m uv sync --frozen
  if ($LASTEXITCODE -ne 0) {
    throw "python -m uv sync --frozen failed"
  }
  if (-not (Test-Path $venvPython)) {
    throw "Project virtual environment was not created: $venvPython"
  }
  return $venvPython
}

function Ensure-FrontendDeps {
  $nodeModules = Join-Path $ProjectDir "frontend\node_modules"
  if (-not (Test-Path $nodeModules)) {
    Write-Info "Installing frontend dependencies..."
    Push-Location (Join-Path $ProjectDir "frontend")
    try {
      & npm install
      if ($LASTEXITCODE -ne 0) {
        throw "npm install failed"
      }
    } finally {
      Pop-Location
    }
  }
}

function Start-Infra {
  Assert-DockerReady
  Assert-InfraPortFreeOrCurrentCompose $PostgresPort "PostgreSQL" $PostgresService
  if (-not $UseRootCompose) {
    Assert-InfraPortFreeOrCurrentCompose $AuthPostgresPort "Auth Postgres" $AuthPostgresService
  }
  if ($UseRootCompose) {
    Write-Info "Starting root Docker PostgreSQL with Compose project '$ComposeProject'; Redis uses $RedisHost`:$RedisPort..."
    Invoke-Compose @("up", "-d", "postgres")
  } else {
    Write-Info "Starting Agent Docker PostgreSQL infra (db/auth_db) with Compose project '$ComposeProject'; Redis uses $RedisHost`:$RedisPort..."
    Invoke-Compose @("up", "-d", "db", "auth_db")
  }
}

function Start-Backend {
  if (Test-ProjectPortRunning $BackendPort $BackendPidFile) {
    Write-Info "Backend already running on $BackendPort"
    return
  }
  Assert-PortFreeOrProjectOwned $BackendPort "Backend"
  $python = Ensure-PythonEnv
  Clear-LogFiles @($BackendOutLog, $BackendErrLog)
  Invoke-DatabaseMigrations $python
  Write-Info "Starting backend on http://0.0.0.0:$BackendPort"
  $process = Start-Process -FilePath $python `
    -ArgumentList @("-m", "uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "$BackendPort", "--reload", "--reload-dir", "backend") `
    -WorkingDirectory $ProjectDir `
    -RedirectStandardOutput $BackendOutLog `
    -RedirectStandardError $BackendErrLog `
    -WindowStyle Hidden `
    -PassThru
  Set-Content -LiteralPath $BackendPidFile -Value $process.Id
  Wait-ProjectPortReady $BackendPort "Backend" $BackendPidFile $BackendErrLog 45
}

function Start-Frontend {
  if (Test-ProjectPortRunning $FrontendPort $FrontendPidFile) {
    if (Test-FrontendHealthy $FrontendPort $FrontendBasePath) {
      Write-Info "Frontend already running on $FrontendPort"
      return
    }
    Write-Info "Frontend owns port $FrontendPort but page or API proxy is not healthy; restarting frontend."
    Stop-PidFileProcess $FrontendPidFile "frontend"
    Stop-ProjectProcessByPort $FrontendPort "frontend"
  }
  Assert-PortFreeOrProjectOwned $FrontendPort "Frontend"
  Ensure-FrontendDeps
  Clear-FrontendDevCache
  $nextBin = Join-Path $ProjectDir "frontend\node_modules\next\dist\bin\next"
  if (-not (Test-Path $nextBin)) {
    throw "Next.js CLI not found: $nextBin"
  }
  Write-Info "Starting frontend on http://0.0.0.0:$FrontendPort"
  $env:NEXT_PUBLIC_API_PORT = "$BackendPort"
  $env:NEXT_PUBLIC_BASE_PATH = "$FrontendBasePath"
  $env:NEXT_PUBLIC_ERP_ENTRY_URL = (Get-ProjectSetting "NEXT_PUBLIC_ERP_ENTRY_URL" "http://127.0.0.1:18080")
  $env:NEXT_PUBLIC_AGENT_STANDALONE_AUTH = (Get-ProjectSetting "NEXT_PUBLIC_AGENT_STANDALONE_AUTH" "false")
  $env:LAN_HOST = "$LanAddress"
  $env:NEXT_ALLOWED_DEV_ORIGINS = (@("localhost", "127.0.0.1", $LanAddress) | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }) -join ","
  [Environment]::SetEnvironmentVariable("NEXT_PUBLIC_API_PORT", "$BackendPort", "Process")
  [Environment]::SetEnvironmentVariable("NEXT_PUBLIC_BASE_PATH", "$FrontendBasePath", "Process")
  [Environment]::SetEnvironmentVariable("NEXT_PUBLIC_ERP_ENTRY_URL", $env:NEXT_PUBLIC_ERP_ENTRY_URL, "Process")
  [Environment]::SetEnvironmentVariable("NEXT_PUBLIC_AGENT_STANDALONE_AUTH", $env:NEXT_PUBLIC_AGENT_STANDALONE_AUTH, "Process")
  [Environment]::SetEnvironmentVariable("LAN_HOST", "$LanAddress", "Process")
  [Environment]::SetEnvironmentVariable("NEXT_ALLOWED_DEV_ORIGINS", $env:NEXT_ALLOWED_DEV_ORIGINS, "Process")
  $process = Start-Process -FilePath "node.exe" `
    -ArgumentList @($nextBin, "dev", "--hostname", "0.0.0.0", "--port", "$FrontendPort") `
    -WorkingDirectory (Join-Path $ProjectDir "frontend") `
    -RedirectStandardOutput $FrontendOutLog `
    -RedirectStandardError $FrontendErrLog `
    -WindowStyle Hidden `
    -PassThru
  Set-Content -LiteralPath $FrontendPidFile -Value $process.Id
  Wait-ProjectPortReady $FrontendPort "Frontend" $FrontendPidFile $FrontendErrLog 60
  Wait-FrontendHealthy $FrontendPort $FrontendBasePath 90
}

function Stop-PidFileProcess([string]$PidFile, [string]$Name) {
  if (-not (Test-Path $PidFile)) {
    return
  }
  $processId = [int](Get-Content -LiteralPath $PidFile | Select-Object -First 1)
  $process = Get-Process -Id $processId -ErrorAction SilentlyContinue
  if ($null -ne $process) {
    if (Test-ProjectProcess $processId) {
      Write-Info "Stopping $Name PID $processId"
      Stop-ProcessTree $processId
    } else {
      Write-Info "Skip $Name PID $processId because it is not from this project"
    }
  }
  Remove-Item -LiteralPath $PidFile -Force -ErrorAction SilentlyContinue
}

function Stop-ProjectProcessByPort([int]$Port, [string]$Name) {
  $owner = Get-PortOwner $Port
  if ($null -eq $owner) {
    return
  }
  $processId = [int]$owner.OwningProcess
  if (Test-ProjectProcess $processId) {
    Write-Info "Stopping $Name on port $Port PID $processId"
    Stop-ProcessTree $processId
  } else {
    Write-Info "Skip $Name on port $Port because it is not from this project"
  }
}

function Start-All {
  Ensure-EnvFile
  Initialize-AgentRuntimeEnvironment
  Start-Infra
  $python = Ensure-PythonEnv
  Invoke-StartupCacheCleanup $python
  Start-Backend
  Start-Frontend
  $entryPath = "$FrontendBasePath/chat"
  Write-Info "Started. Agent direct debug URL: http://127.0.0.1:$FrontendPort$entryPath"
  Write-Info "User entry remains ERP frontend. Do not use Agent direct URL as a login entry."
  if ($LanAddress -ne "127.0.0.1") {
    Write-Info "Agent direct debug LAN URL: http://$LanAddress`:$FrontendPort$entryPath"
  }
}

function Stop-All {
  Stop-PidFileProcess $FrontendPidFile "frontend"
  Stop-PidFileProcess $BackendPidFile "backend"
  Stop-ProjectProcessByPort $FrontendPort "frontend"
  Stop-ProjectProcessByPort $BackendPort "backend"
  if ($UseRootCompose) {
    Write-Info "Root Docker PostgreSQL is shared with ERP and is left running. Redis is shared at $RedisHost`:$RedisPort."
  } else {
    Write-Info "Stopping Agent Docker Compose services for project '$ComposeProject'..."
    Invoke-Compose @("stop", "db", "auth_db")
  }
  Write-Info "Stopped current project services only."
}

function Show-Status {
  Initialize-AgentRuntimeEnvironment
  Write-Info "Project: $ProjectDir"
  Write-Info "Backend port $BackendPort project-owned: $(Test-ProjectPortRunning $BackendPort $BackendPidFile)"
  Write-Info "Frontend port $FrontendPort project-owned: $(Test-ProjectPortRunning $FrontendPort $FrontendPidFile)"
  Write-Info "Compose file: $ComposeFile"
  Write-Info "PostgreSQL configured host port $PostgresPort, running published ports: $((Get-ComposePublishedPorts $PostgresService 5432) -join ', ')"
  if (-not $UseRootCompose) {
    Write-Info "Auth Postgres configured host port $AuthPostgresPort, running published ports: $((Get-ComposePublishedPorts $AuthPostgresService 5432) -join ', ')"
  }
  Write-Info "Redis configured URL: $RedisUrl"
  Write-Info "Backend PID file running: $(Test-PidFileRunning $BackendPidFile)"
  Write-Info "Frontend PID file running: $(Test-PidFileRunning $FrontendPidFile)"
  Invoke-Compose @("ps")
}

$backendRunning = Test-ProjectPortRunning $BackendPort $BackendPidFile
$frontendRunning = Test-ProjectPortRunning $FrontendPort $FrontendPidFile

switch ($Action) {
  "start" { Start-All }
  "stop" { Stop-All }
  "status" { Show-Status }
  "toggle" {
    if ($backendRunning -and $frontendRunning) {
      Stop-All
    } else {
      Start-All
    }
  }
}

