# ERP + CAI_GOU 单文件夹部署启动文档

本文覆盖在新电脑拿到合并后的 `ERPsystem` 部署包后，在同一个项目目录内完成解压、依赖准备、数据库准备、启动、验证和停止的全流程。

## 1. 当前部署口径

当前是单仓库合并、双服务编排运行：ERP 仍是主控系统，CAI_GOU 放在 ERP 后端目录下作为采购 AI 协同子系统独立启动。

```text
ERP_CAIGOU_DEPLOY/
  ERPsystem/
    start_all.ps1
    stop_all.ps1
    ruoyi-fastapi-backend/
      CAI_GOU/
        docker-compose.yml
        backend/
        frontend/
        alembic.ini
    ruoyi-fastapi-frontend/
```

关键边界：

- `ERPsystem` 是主控系统，负责 ERP 主数据、采购订单、权限、菜单和正式业务闭环。
- `ERPsystem\ruoyi-fastapi-backend\CAI_GOU` 是供应商 AI 协同子系统，负责 AI 会话、询价、报价、接单、拒单、跟单和回调事件。
- `ERPsystem\start_all.ps1` 默认会从 `ERPsystem\ruoyi-fastapi-backend\CAI_GOU` 查找 CAI_GOU。
- 如果 CAI_GOU 放在其他目录，启动时必须显式传 `-CaiGouRoot`。

## 2. 新电脑前置环境

新电脑至少准备：

| 组件 | 建议版本 | 用途 |
| --- | --- | --- |
| Windows | Windows 10/11 | 当前脚本按 PowerShell + Windows 路径编写。 |
| PowerShell | 5.1 或 7.x | 执行启动、停止和检查命令。 |
| Docker Desktop | 支持 Compose v2 | 启动 CAI_GOU 的 PostgreSQL、认证库和 Redis。 |
| Python | 3.10+，推荐 3.10/3.11 | CAI_GOU 后端、ERP 后端和 uv。本机已用 3.13.9 实测可启动。 |
| uv | 当前最新版即可 | 管理 CAI_GOU 与 ERP 后端 Python 依赖。 |
| Node.js | 22 LTS 优先 | ERP 前端 Vite 和 CAI_GOU 前端 Next.js。 |
| npm | 随 Node 安装 | 安装和启动前端依赖。 |

必须确认：

```powershell
docker info
python --version
python -m uv --version
node --version
npm --version
```

如果 `docker info` 报权限或 Docker Engine 未启动，先打开 Docker Desktop，再重新执行。

当前统一启动口径已实测为 uv 模式：删除本机 conda `ruoyi` 环境和 `ERPsystem\ruoyi-fastapi-backend\.venv` 后，执行 `ERPsystem\start_all.bat` 可自动重建 ERP 后端 `.venv` 并启动完整服务。因此新电脑不要求安装 Miniconda/Anaconda，也不要求存在 `ruoyi` conda 环境。

## 3. 压缩包内容要求

部署压缩包应在解压后直接形成一个父目录，父目录下至少有：

```text
ERP_CAIGOU_DEPLOY/
  ERPsystem/
    ruoyi-fastapi-backend/
      CAI_GOU/
```

必须包含：

| 路径 | 用途 |
| --- | --- |
| `ERPsystem\start_all.ps1` | 统一启动两个项目。 |
| `ERPsystem\stop_all.ps1` | 停止统一启动脚本拉起的进程和基础服务。 |
| `ERPsystem\ruoyi-fastapi-backend\requirements.txt` | ERP 后端 Python 依赖。 |
| `ERPsystem\ruoyi-fastapi-frontend\package.json` | ERP 前端依赖。 |
| `ERPsystem\ruoyi-fastapi-backend\CAI_GOU\docker-compose.yml` | CAI_GOU 本地 PostgreSQL、认证库、Redis。 |
| `ERPsystem\ruoyi-fastapi-backend\CAI_GOU\pyproject.toml`、`ERPsystem\ruoyi-fastapi-backend\CAI_GOU\uv.lock` | CAI_GOU 后端 uv 依赖定义。 |
| `ERPsystem\ruoyi-fastapi-backend\CAI_GOU\frontend\package.json` | CAI_GOU 前端依赖。 |

如果需要本地恢复数据库，压缩包还应包含：

```text
ERP_CAIGOU_DEPLOY/
  db_dumps/
    erp_postgres.dump
    cai_gou.dump
    cai_gou_auth.dump
```

## 4. 新电脑解压

建议解压到不含空格的路径，例如：

```powershell
New-Item -ItemType Directory -Force -Path D:\ERP_CAIGOU_DEPLOY | Out-Null
Expand-Archive -Path D:\ERP_CAIGOU_DEPLOY_PACK.zip -DestinationPath D:\ERP_CAIGOU_DEPLOY -Force
```

解压后必须满足：

```text
D:\ERP_CAIGOU_DEPLOY\ERPsystem\start_all.ps1
D:\ERP_CAIGOU_DEPLOY\ERPsystem\ruoyi-fastapi-backend\CAI_GOU\docker-compose.yml
```

快速检查：

```powershell
Test-Path D:\ERP_CAIGOU_DEPLOY\ERPsystem\start_all.ps1
Test-Path D:\ERP_CAIGOU_DEPLOY\ERPsystem\ruoyi-fastapi-backend\CAI_GOU\docker-compose.yml
```

两个命令都应返回 `True`。

## 5. 新电脑首次依赖安装

以下命令在新电脑执行。

### 5.1 CAI_GOU 后端依赖

`ERPsystem\start_all.ps1` 会在发现 `ERPsystem\ruoyi-fastapi-backend\CAI_GOU\.venv\Scripts\python.exe` 不存在时自动执行：

```powershell
Set-Location D:\ERP_CAIGOU_DEPLOY\ERPsystem\ruoyi-fastapi-backend\CAI_GOU
python -m uv sync --frozen
```

因此最简单方式是先确认 uv 可用，然后直接双击 `ERPsystem\start_all.bat`。

如果希望启动前手动准备一次，也可以执行：

```powershell
Set-Location D:\ERP_CAIGOU_DEPLOY\ERPsystem\ruoyi-fastapi-backend\CAI_GOU
python -m pip install --user uv
python -m uv sync --frozen
```

如果 `.env` 不存在：

```powershell
Copy-Item .env.example .env
```

建议确认 `.env` 至少包含这些值：

```text
COMPOSE_PROJECT_NAME=cai_gou
DATABASE_URL=postgresql+asyncpg://cai_gou:cai_gou@localhost:19432/cai_gou
AUTH_DATABASE_URL=postgresql+asyncpg://cai_gou_auth:cai_gou_auth@localhost:19433/cai_gou_auth
REDIS_URL=redis://localhost:19379/0
PROCUREMENT_BASE_URL=http://127.0.0.1:9099
```

如需真实 LLM，补充：

```text
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=你的 key
```

### 5.2 CAI_GOU 前端依赖

`start_all.ps1` 会在发现 `ERPsystem\ruoyi-fastapi-backend\CAI_GOU\frontend\node_modules` 不存在时自动执行 `npm install`。

如果希望启动前手动准备一次，也可以执行：

```powershell
Set-Location D:\ERP_CAIGOU_DEPLOY\ERPsystem\ruoyi-fastapi-backend\CAI_GOU\frontend
npm install
```

### 5.3 ERP 后端依赖

当前 `ERPsystem\start_all.ps1` 默认使用 uv 管理 ERP 后端依赖。最简单方式是跳过手动安装，直接执行 `start_all.bat`，脚本会在发现 `ruoyi-fastapi-backend\.venv\Scripts\python.exe` 不存在时自动执行：

```powershell
Set-Location D:\ERP_CAIGOU_DEPLOY\ERPsystem\ruoyi-fastapi-backend
python -m uv venv .venv
python -m uv pip install --python .\.venv\Scripts\python.exe -r .\requirements.txt
```

如果希望启动前手动准备一次，也可以执行：

```powershell
Set-Location D:\ERP_CAIGOU_DEPLOY\ERPsystem\ruoyi-fastapi-backend
python -m pip install --user uv
python -m uv venv .venv
python -m uv pip install --python .\.venv\Scripts\python.exe -r .\requirements.txt
```

如果新电脑已有可用 conda 环境，也可以保留兼容用法，但这只是可选项，不是默认部署要求。不需要 `conda activate`，设置 `PYTHON_ENV` 指向该环境目录即可：

```powershell
$env:PYTHON_ENV = "C:\Users\你的用户\.conda\envs\ruoyi"
Set-Location D:\ERP_CAIGOU_DEPLOY\ERPsystem
.\start_all.ps1
```

脚本会直接调用 `PYTHON_ENV\python.exe`，如果是普通 venv 目录，也支持 `PYTHON_ENV\Scripts\python.exe`。

确认 ERP 后端实际使用 uv 环境：

```powershell
Test-Path D:\ERP_CAIGOU_DEPLOY\ERPsystem\ruoyi-fastapi-backend\.venv\Scripts\python.exe
D:\ERP_CAIGOU_DEPLOY\ERPsystem\ruoyi-fastapi-backend\.venv\Scripts\python.exe -c "import sys; print(sys.executable)"
```

### 5.4 ERP 前端依赖

`start_all.ps1` 会在发现 `ERPsystem\ruoyi-fastapi-frontend\node_modules` 不存在时自动执行 `npm install`。

如果希望启动前手动准备一次，也可以执行：

```powershell
Set-Location D:\ERP_CAIGOU_DEPLOY\ERPsystem\ruoyi-fastapi-frontend
npm install
```

注意：ERP 前端 Vite 当前默认端口是 `80`，如果新电脑已有 IIS、Nginx、Apache 或其他程序占用 `80`，启动会失败。可先检查：

```powershell
cmd /c netstat -ano | findstr ":80"
```

## 6. 数据库部署模式

### 模式 A：推荐，继续使用现有 ERP 远端库

适合新电脑能访问内网数据库 `192.168.3.178:5432` 的场景。

特点：

- ERP 仍使用 `ruoyi-fastapi-backend\.env.dev` 里的 PostgreSQL：`192.168.3.178:5432/postgres`。
- CAI_GOU 使用本机 Docker PostgreSQL：`19432`、`19433`。
- Redis 在统一启动脚本下共用 CAI_GOU Docker Redis：`127.0.0.1:19379`，ERP 使用 DB 2，CAI_GOU 使用 DB 0。

启动前只需确认新电脑能连通 ERP 数据库：

```powershell
Test-NetConnection 192.168.3.178 -Port 5432
```

### 模式 B：完全迁到新电脑本地库

适合新电脑离开原内网或要做离线演示的场景。

当前仓库的 `docker-compose.pg.yml` 引用了 `ruoyi-fastapi-backend/sql/ruoyi-fastapi-pg.sql`，但当前项目里没有这个完整初始化文件。因此本地 ERP 数据库部署必须依赖数据库 dump，不能只靠 compose 自动初始化完整业务数据。

先创建空初始化文件，避免 Docker 挂载缺失文件失败：

```powershell
Set-Location D:\ERP_CAIGOU_DEPLOY\ERPsystem
New-Item -ItemType File -Force -Path .\ruoyi-fastapi-backend\sql\ruoyi-fastapi-pg.sql | Out-Null
```

启动 ERP 本地 PostgreSQL：

```powershell
docker compose -f .\docker-compose.pg.yml up -d ruoyi-pg
```

恢复 ERP dump 到 `postgres` 数据库，保持与 `.env.dev` 的 `DB_DATABASE = 'postgres'` 一致：

```powershell
docker cp D:\ERP_CAIGOU_DEPLOY\db_dumps\erp_postgres.dump ruoyi-pg:/tmp/erp_postgres.dump
docker exec ruoyi-pg pg_restore -U postgres -d postgres --clean --if-exists /tmp/erp_postgres.dump
```

如果要恢复 CAI_GOU 两个库：

```powershell
Set-Location D:\ERP_CAIGOU_DEPLOY\ERPsystem\ruoyi-fastapi-backend\CAI_GOU
docker compose --project-name cai_gou up -d db auth_db redis

docker cp D:\ERP_CAIGOU_DEPLOY\db_dumps\cai_gou.dump cai_gou-db-1:/tmp/cai_gou.dump
docker exec cai_gou-db-1 pg_restore -U cai_gou -d cai_gou --clean --if-exists /tmp/cai_gou.dump

docker cp D:\ERP_CAIGOU_DEPLOY\db_dumps\cai_gou_auth.dump cai_gou-auth_db-1:/tmp/cai_gou_auth.dump
docker exec cai_gou-auth_db-1 pg_restore -U cai_gou_auth -d cai_gou_auth --clean --if-exists /tmp/cai_gou_auth.dump
```

本地 ERP DB 模式启动时用：

```powershell
Set-Location D:\ERP_CAIGOU_DEPLOY\ERPsystem
.\start_all.ps1 -ErpDbMode postgres-compose
```

注意：当前脚本在 `postgres-compose` 模式下会同时启动 `ruoyi-redis`，并让 ERP 使用 `127.0.0.1:16379`，不是共用 CAI_GOU 的 `19379`。如果要求本地 ERP DB 同时仍共用 CAI_GOU Redis，需要再调整 `start_all.ps1`。

## 7. 一键启动

推荐模式 A 的启动命令：

```powershell
Set-Location D:\ERP_CAIGOU_DEPLOY\ERPsystem
.\start_all.ps1
```

也可以双击：

```text
D:\ERP_CAIGOU_DEPLOY\ERPsystem\start_all.bat
```

启动脚本会做这些事：

1. 启动 CAI_GOU Docker 基础服务：`db`、`auth_db`、`redis`。
2. 等待 CAI_GOU Redis `127.0.0.1:19379` 可用。
3. 设置 ERP 进程环境变量：
   - `APP_RELOAD=false`
   - `PROCUREMENT_AI_BASE_URL=http://127.0.0.1:19080`
   - `PROCUREMENT_AI_CALLBACK_BASE_URL=http://127.0.0.1:9099`
   - `REDIS_HOST=127.0.0.1`
   - `REDIS_PORT=19379`
   - `REDIS_DATABASE=2`
4. 设置 CAI_GOU 回调 ERP 的环境变量：
   - `PROCUREMENT_BASE_URL=http://127.0.0.1:9099`
   - `PROCUREMENT_CALLBACK_QUOTE_PATH=/api/agent/procurement/quote-results`
   - `PROCUREMENT_CALLBACK_ACCEPTANCE_PATH=/api/agent/procurement/order-acceptance`
   - `PROCUREMENT_CALLBACK_EXCEPTION_PATH=/api/agent/procurement/exceptions`
   - `PROCUREMENT_CALLBACK_FOLLOWUP_PATH=/api/agent/procurement/followups`
5. 解析 CAI_GOU 后端 Python 环境：优先 `PYTHON_ENV`，否则缺 `.venv` 时执行 `python -m uv sync --frozen`。
6. 执行 CAI_GOU Alembic 迁移。
7. 启动 CAI_GOU 后端：`http://127.0.0.1:19080`。
8. 如 CAI_GOU 前端缺 `node_modules`，自动执行 `npm install`。
9. 启动 CAI_GOU 前端：`http://127.0.0.1:19081`。
10. 解析 ERP 后端 Python 环境：优先 `PYTHON_ENV`，否则使用 uv 创建并使用 `ruoyi-fastapi-backend\.venv`。
11. 启动 ERP 后端：`http://127.0.0.1:9099`。
12. 如 ERP 前端缺 `node_modules`，自动执行 `npm install`。
13. 启动 ERP 前端：默认 `http://127.0.0.1`。

已验证场景：

- 删除 `C:\Users\lutonglin\.conda\envs\ruoyi` 后仍可启动。
- 删除 `ERPsystem\ruoyi-fastapi-backend\.venv` 后，`start_all.bat` 会通过 uv 重新创建。
- 删除 `ERPsystem\ruoyi-fastapi-backend\CAI_GOU\.venv` 后，`start_all.bat` 会通过 `python -m uv sync --frozen` 重新创建。
- 删除两个前端 `node_modules` 后，`start_all.bat` 会在启动前自动 `npm install`。
- ERP 采购桥健康检查返回 `code=200`、`success=true`。

如 CAI_GOU 不在默认内置目录，使用：

```powershell
.\start_all.ps1 -CaiGouRoot "D:\SomePath\CAI_GOU"
```

## 8. 启动后验证

### 8.1 进程和端口

```powershell
cmd /c netstat -ano | findstr "80 9099 19080 19081 19379 19432 19433"
```

应看到：

- ERP 后端：`9099`
- CAI_GOU 后端：`19080`
- CAI_GOU 前端：`19081`
- CAI_GOU Redis：`19379`
- CAI_GOU 业务库：`19432`
- CAI_GOU 认证库：`19433`
- ERP 前端：`80`

### 8.2 Docker 容器

```powershell
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```

推荐模式 A 下应看到：

```text
cai_gou-db-1
cai_gou-auth_db-1
cai_gou-redis-1
```

### 8.3 HTTP 健康检查

CAI_GOU 后端：

```powershell
Invoke-WebRequest http://127.0.0.1:19080/health -UseBasicParsing
```

ERP 回调桥健康检查：

```powershell
Invoke-WebRequest `
  http://127.0.0.1:9099/api/agent/procurement/health `
  -Headers @{ "x-admin-token" = "change-me" } `
  -UseBasicParsing
```

如果启动时改过 `-ProcurementAiAdminToken`，这里的 `x-admin-token` 要用同一个值。

### 8.4 页面访问

访问：

```text
ERP 前端：http://127.0.0.1
CAI_GOU 前端：http://127.0.0.1:19081/chat
ERP 后端 Swagger：http://127.0.0.1:9099/docs
```

ERP 里进入“采购 AI 会话”后，应嵌入显示 CAI_GOU 的 `/chat?embedded=erp` 页面。

## 9. 停止服务

推荐：

```powershell
Set-Location D:\ERP_CAIGOU_DEPLOY\ERPsystem
.\stop_all.ps1
```

或双击：

```text
D:\ERP_CAIGOU_DEPLOY\ERPsystem\stop_all.bat
```

`stop_all.ps1` 会按 `.runtime\merged\*.pid.json` 停止由 `start_all.ps1` 启动的进程，并停止对应 Docker 基础服务。

## 10. 日志位置

统一启动脚本日志：

```text
ERPsystem\.runtime\merged\logs\
```

常看文件：

| 文件 | 用途 |
| --- | --- |
| `caigou-compose-infra.log` | CAI_GOU Docker 基础设施启动日志。 |
| `caigou-alembic.log` | CAI_GOU 数据库迁移日志。 |
| `caigou-backend.err.log` | CAI_GOU 后端错误。 |
| `caigou-frontend.err.log` | CAI_GOU 前端错误。 |
| `erp-backend.err.log` | ERP 后端错误。 |
| `erp-frontend.err.log` | ERP 前端错误。 |

单独 CAI_GOU 脚本日志：

```text
ERPsystem\ruoyi-fastapi-backend\CAI_GOU\logs\
```

## 11. 常见问题

### 11.1 `CAI_GOU root not found`

目录结构不对。必须是：

```text
ERP_CAIGOU_DEPLOY/
  ERPsystem/
    start_all.ps1
    ruoyi-fastapi-backend/
      CAI_GOU/
        docker-compose.yml
```

或者启动时传：

```powershell
.\start_all.ps1 -CaiGouRoot "D:\真实路径\CAI_GOU"
```

### 11.2 `No module named uv` 或 `python -m uv` 失败

ERP 后端默认通过 uv 创建 `.venv` 并安装依赖。先安装 uv：

```powershell
python -m pip install --user uv
python -m uv --version
```

如果 `uv` 缓存权限异常，可以指定项目内缓存后重试：

```powershell
$env:UV_CACHE_DIR = "D:\ERP_CAIGOU_DEPLOY\ERPsystem\.runtime\uv-cache"
Set-Location D:\ERP_CAIGOU_DEPLOY\ERPsystem
.\start_all.ps1
```

如果要使用已有 conda 环境，不需要让脚本执行 `conda activate`，只需要设置：

```powershell
$env:PYTHON_ENV = "C:\Users\你的用户\.conda\envs\ruoyi"
```

如果不想使用 conda，确认 `PYTHON_ENV` 没有被全局设置：

```powershell
[Environment]::GetEnvironmentVariable("PYTHON_ENV", "User")
[Environment]::GetEnvironmentVariable("PYTHON_ENV", "Machine")
```

两个命令为空时，`start_all.bat` 会走 uv 默认模式。

### 11.3 `No module named alembic`

如果启动时出现：

```text
python.exe: No module named alembic
caigou-alembic failed with exit code 1
```

原因通常是 `ERPsystem\ruoyi-fastapi-backend\CAI_GOU\.venv` 被清理后，旧脚本退回到了系统 Python，而系统 Python 没有安装 CAI_GOU 依赖。当前 `start_all.ps1` 已修正为：

- 优先使用 `ERPsystem\ruoyi-fastapi-backend\CAI_GOU\.venv\Scripts\python.exe`。
- 如果 `.venv` 不存在，自动执行 `python -m uv sync --frozen`。
- 然后再执行 `python -m alembic upgrade head`。

处理方式：

```powershell
Set-Location D:\ERP_CAIGOU_DEPLOY\ERPsystem
.\start_all.bat
```

如果仍失败，先确认 uv 可用：

```powershell
python -m uv --version
```

### 11.4 ERP 前端端口 80 被占用

`ruoyi-fastapi-frontend\vite.config.js` 里当前写死：

```js
server: {
  port: 80
}
```

如果新电脑端口 80 被占用，可以先停掉占用进程，或把端口改成其他值后再启动。

### 11.5 ERP 后端连不上数据库

模式 A 下先检查：

```powershell
Test-NetConnection 192.168.3.178 -Port 5432
```

不通就不能使用远端 ERP 库，需要改走模式 B，恢复 `erp_postgres.dump` 到本地 PostgreSQL。

### 11.5 ERP 回调桥健康检查失败

检查顺序：

1. `http://127.0.0.1:19080/health` 是否能访问。
2. `PROCUREMENT_AI_BASE_URL` 是否是 `http://127.0.0.1:19080`。
3. `x-admin-token` 是否和启动时 `-ProcurementAiAdminToken` 一致。
4. 查看 `ERPsystem\.runtime\merged\logs\erp-backend.err.log`。

如果日志里出现旧路径，例如：

```text
C:\Users\...\.conda\envs\ruoyi\Lib\site-packages\...
```

说明 9099 端口可能还有旧 ERP 后端残留进程。先停止再重启：

```powershell
Set-Location D:\ERP_CAIGOU_DEPLOY\ERPsystem
.\stop_all.ps1
cmd /c netstat -ano | findstr ":9099"
```

如果仍有 `LISTENING`，按 PID 精确停止后再执行 `start_all.bat`。当前 `start_all.ps1` 已设置 `APP_RELOAD=false`，用于避免 uvicorn reload 残留旧 Python 子进程。

### 11.6 Docker 端口冲突

CAI_GOU 默认占用：

```text
19432, 19433, 19379
```

检查：

```powershell
cmd /c netstat -ano | findstr "19432 19433 19379"
```

如果被其他服务占用，调整 `ERPsystem\ruoyi-fastapi-backend\CAI_GOU\.env` 中的端口，并同步 `DATABASE_URL`、`AUTH_DATABASE_URL`、`REDIS_URL`。

### 11.7 新电脑完全不能联网

离线部署需要额外把以下内容一起打包：

- Docker 镜像：`postgres:16`、`redis:7`。
- CAI_GOU `.venv` 或 Python wheelhouse。
- ERP `.venv` 或 Python wheelhouse。
- 两个前端的 `node_modules` 或 npm 离线缓存。
- 如果使用 DeepSeek 或其他外部 LLM，新电脑仍需要能访问对应模型服务；否则只能改成可用的本地模型或 mock。

离线包体积会很大；除非确认新电脑没有网络，否则推荐按本文默认方式在新电脑重新安装依赖。

## 12. 最小验收清单

完成部署后逐项确认：

- `D:\ERP_CAIGOU_DEPLOY\ERPsystem\ruoyi-fastapi-backend\CAI_GOU` 存在。
- `ERPsystem\ruoyi-fastapi-backend\.venv\Scripts\python.exe` 存在，且不是必须存在 conda `ruoyi` 环境。
- `docker ps` 看到 `cai_gou-db-1`、`cai_gou-auth_db-1`、`cai_gou-redis-1`。
- `http://127.0.0.1:19080/health` 正常。
- `http://127.0.0.1:9099/api/agent/procurement/health` 带 token 正常。
- ERP 前端能打开。
- ERP 前端的“采购 AI 会话”能显示 CAI_GOU 页面。
- ERP 后端日志没有数据库连接失败。
- CAI_GOU 后端日志没有 Alembic 迁移失败。
