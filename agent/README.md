# Agent

Agent 是深度内嵌在 ERP 内的采购 AI 对话协同子系统。当前架构以 ERP 传入的角色 key、ERP token 或短期 handoff 为入口依据，由前端路由加载对应角色工作台和会话，由后端按 activeRole 裁剪 prompt、skills 和任务权限，最后通过多套任务流协同 ERP 完成采购相关待办、询价、报价、接单、跟单和回调。

当前长期架构说明以仓库根目录 `docs/Agent子系统/参考资料/2026-06-12_Agent项目流程架构说明.md` 为准；本 README 只作为快速入口和启动说明。

## 项目定位

Agent 的目标不是替代 ERP 主系统，而是在 ERP 权威流程上提供一套按角色聚焦的 AI 协同层：

- ERP 负责登录、组织、角色、供应商身份、采购主数据、审批和业务单据状态。
- Agent 前端根据 ERP 菜单传入的 `roleResident / aiRole / roleKey` 加载角色工作台、长期对话、待办入口和任务卡。
- Agent 后端通过 ERP token 或 handoff 获取 `ErpUserContext`，再按角色画像决定 activeRole、system prompt、allowed skills 和可展示能力。
- Agent 本地数据库保存会话、事件、任务卡快照、采购协同投影和 outbox，不作为 ERP 主业务数据权威。
- Agent 通过采购员任务流、供应商订单流、审批/设计交互流、角色主动消息流和 outbox worker 协调 ERP。

## 当前能力

- ERP token / handoff 身份校验，本地登录仅保留为开发调试和历史兼容。
- 角色工作台、长期角色对话、待办事项和角色常驻会话。
- 基于角色画像的 prompt、skills 白名单、前端能力和任务卡隔离。
- 普通 AI 对话、流式回复、reasoning、metrics 和富消息渲染。
- 会话创建、恢复、删除、事件快照和 SSE 事件重放。
- 采购主管审批后投射采购员任务，采购员确认固定拆单分组收货地区并发布询价。
- 供应商询价报价、ERP award 后正式接单、拒单、异常反馈和发货登记。
- 采购报价截单/到期提交 ERP、正式接单超时、跟单任务和 outbox 回调 ERP。
- 基础文件上传归槽、设计上传解析入口和通用 YAML 文件读取能力。
- 根级 Docker Compose 本地基础设施
- Windows 统一启动脚本

## 不包含内容

- 不作为 ERP 主系统，不维护生产账号、组织、角色、供应商身份或采购主数据权威。
- 不绕过 ERP 鉴权、审批、拆单、比价、订单、到货和入库等主业务状态判断。
- 不恢复旧的 Agent 独立上传、审批、拆单、下单全流程 demo。
- 不包含刀具库、加工参数库、NX/CAD worker、MCP、MinIO 等旧制造 demo 能力。
- 仓库、排产、品质、加工方等预留或暂停角色是否开放，以 `../docs/Agent子系统/参考资料/2026-06-12_角色能力矩阵.md` 为准。

## 技术栈

- Backend: FastAPI，入口 `backend/app/main.py`
- Frontend: Next.js，目录 `frontend/`
- Python 管理: `uv`
- 数据库: 根级 Docker PostgreSQL 16 中的 `agent` 数据库
- 认证库: 根级 Docker PostgreSQL 16 中的 `agent_auth` 数据库
- 缓存和会话状态: Redis 7
- ORM / 迁移: SQLAlchemy Async + Alembic
- 配置: `.env` + Pydantic Settings
- 日志: structlog JSON 日志
- AI 编排: LLM adapter、role profiles、skill router、事件重放和采购任务服务

## 目录结构

```text
backend/
  app/
    agent/        对话编排、角色画像、skills、prompt 和主动角色消息
    routers/      FastAPI 路由，包含会话、消息、采购、外部入站和 SSE
    services/     会话、事件、采购订单、采购员任务、outbox、文件和用户服务
    db/           数据模型和迁移
    llm/          LLM 适配器
    yaml_parser.py
frontend/
  src/
    app/          Next.js 页面、角色入口、会话页和后端代理
    components/   对话框、侧边栏、任务卡、富消息和供应商订单面板
    lib/          API、认证、ERP token/handoff、角色能力和本地设置
    stores/       会话、事件和工作台状态
scripts/startup/  Windows 启动与缓存清理脚本
docker-compose.yml  Agent 独立调试用；默认由仓库根 docker-compose.dev.yml 管理基础设施
pyproject.toml
```

## 默认端口

Agent 使用 `19xxx` 端口段，避免和旧 Agent 项目的 `18xxx` 端口冲突。

| 服务 | 端口 |
| --- | --- |
| Backend | `19080` |
| Frontend | `19081` |
| PostgreSQL | `15432` |
| Redis | `192.168.3.5:16379` |

## 本地启动

默认在 ERPsystem 根目录统一启动：

```powershell
.\start_all.ps1
.\scripts\check_runtime.ps1
```

如果同事误从 `agent/` 目录双击 `toggle_services.bat` 或 `start_local.bat`，这两个 bat 也会委托根目录 `start_all.ps1`，启动完成后打开 ERP 前端 `http://127.0.0.1:18080`，不会再打开 Agent 独立登录页。

首次准备通常由根启动脚本自动完成。需要单独调试 Agent 时，可在 `agent/` 下准备依赖：

```powershell
python -m pip install --user uv
python -m uv sync --frozen
Copy-Item .env.example .env
cd frontend
npm install
cd ..
```

ERP 用户入口：

```text
http://127.0.0.1:18080
```

Agent 直连只作为开发调试入口：

```text
http://127.0.0.1:19081/ai/agent/chat
```

直连地址不作为登录入口。默认情况下，访问 `http://127.0.0.1:19081/ai/agent/login` 只会提示从 ERP 登录进入；只有显式设置 `NEXT_PUBLIC_AGENT_STANDALONE_AUTH=true` 时，才显示 Agent 独立账号登录/注册页面。

## Docker 调试

默认基础设施由仓库根目录 `docker-compose.dev.yml` 启动 PostgreSQL，包含 `erp`、`agent`、`agent_auth` 三个数据库；Redis 统一连接共享服务 `192.168.3.5:16379`。`agent/docker-compose.yml` 只保留为 Agent 子系统独立调试用，不作为 ERPsystem 默认启动口径，也不再定义本地 Redis。

`agent/start_local.bat` 和 `agent/scripts/startup/toggle_services.ps1` 如果检测到仓库根目录存在 `docker-compose.dev.yml`，会复用根级 Compose project `erpsystem-dev` 的 PostgreSQL；Redis 会在运行时覆盖为 `192.168.3.5:16379`，即使本地旧 `.env` 还残留 `COMPOSE_PROJECT_NAME=agent`、`AGENT_REDIS_PORT=19379`，也不会再创建或连接本地 Redis。

如果 Next dev 进程占用 `19081` 但页面返回 500，脚本会自动清理 `frontend/.next/dev` 并重启前端，处理 Turbopack 开发缓存损坏。

启动成功后脚本不会自动打开 Agent 直连页面，避免误把 Agent 调试端口当成业务入口。正式入口始终是 ERP 前端。

```powershell
cd ..
docker compose --project-name erpsystem-dev -f .\docker-compose.dev.yml up -d postgres
```

如果确实要单独验证 Agent 容器编排，再在 `agent/` 下执行：

```powershell
Copy-Item .env.example .env
docker compose --file docker-compose.yml config --quiet
```

后端容器启动时会自动执行 Alembic 迁移。项目级启动、停止、数据库和 Redis 口径以根目录 [../docs/deployment/local_uv_docker_startup.md](../docs/deployment/local_uv_docker_startup.md) 为准。

## 本地缓存清理

项目内可再生缓存可以用根目录脚本清理：

```powershell
.\clear_cache.bat
```

默认会清理 `.runtime` 中的浏览器验证 profile、临时探针，以及 `frontend/.next` 等前端构建缓存；不会删除 `.venv`、`frontend/node_modules`、上传文件、工作区、数据库 volume。

仅预览将清理的内容：

```powershell
.\clear_cache.bat --deep --include-build --dry-run
```

如需连依赖目录一起清理，可显式加 `--include-deps`；执行后需要重新 `python -m uv sync` 和 `npm install`。

## 手动启动

基础设施：

```powershell
cd ..
docker compose --project-name erpsystem-dev -f .\docker-compose.dev.yml up -d postgres
cd agent
```

首次创建或重建数据库后执行迁移：

```powershell
python -m uv run alembic upgrade head
```

后端：

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 0.0.0.0 --port 19080
```

前端：

```powershell
cd frontend
npm run dev -- -H 0.0.0.0 -p 19081
```

## 环境配置

主要配置在 `.env` 中，默认值可参考 `.env.example`。

常用配置：

- `AGENT_BACKEND_PORT=19080`
- `AGENT_FRONTEND_PORT=19081`
- `DATABASE_URL=postgresql+asyncpg://agent:agent@localhost:15432/agent`
- `AUTH_DATABASE_URL=postgresql+asyncpg://agent_auth:agent_auth@localhost:15432/agent_auth`
- `REDIS_URL=redis://192.168.3.5:16379/0`
- `CORS_ORIGINS=http://127.0.0.1:19081,http://localhost:19081`
- `CORS_ORIGIN_REGEX=^http://...:19081$`，默认允许本机和常见局域网地址访问后端
- `LLM_PROVIDER=deepseek`
- `DEEPSEEK_API_KEY=`

### 本地数据库初始化

默认本地 PostgreSQL 由根目录 `docker-compose.dev.yml` 和 `scripts/docker/postgres-init/` 初始化。它会创建 `erp`、`agent`、`agent_auth` 三个数据库；Agent 后端只连接 `agent` 和 `agent_auth`。

如果修改了本地数据库账号、密码或库名，需要同步确认：

- `DATABASE_URL`
- `AUTH_DATABASE_URL`
- 根目录 `.env.local.example`
- `agent/.env.example`
- `docker-compose.dev.yml`

若旧容器已经用不同账号初始化过，单纯重启容器不会生效；需要删除当前项目的根级数据库 volume 后重建：

```powershell
cd ..
docker compose --project-name erpsystem-dev -f .\docker-compose.dev.yml down --volumes --remove-orphans
docker compose --project-name erpsystem-dev -f .\docker-compose.dev.yml up -d postgres
cd agent
python -m uv run alembic upgrade head
```

默认 LLM 使用 `LLM_PROVIDER=deepseek`。本地可以把 `DEEPSEEK_API_KEY` 放在用户环境
变量中；如果 `.env` 中没有覆盖该变量，后端启动时会读取用户环境变量。

### 清理采购调试数据

如需一键全面清空项目内采购订单、采购任务、Agent 投影和库存运行数据，应在仓库根目录使用项目级脚本。默认只预演并回滚 ERP SQL：

```powershell
cd ..
.\scripts\clear_all_procurement_runtime_data.ps1
```

确认清空：

```powershell
.\scripts\clear_all_procurement_runtime_data.ps1 -Apply
```

该项目级脚本会清理 Agent 本地协同数据、ERP 主库采购运行链路和 ERP 仓库库存运行数据；保留用户、角色、供应商、价格规则、仓库、闲置库 `scrap_inventory / scrap_inventory_flow`、模具、零件、工单等基础主数据和测试样例。

如果只需要清空 Agent 侧采购订单、供应商派发、跟单、回调 outbox、统一任务里的采购任务，以及驻留会话中的采购待办快照，可以在 `agent/` 目录先 dry-run：

```powershell
.\.venv\Scripts\python.exe scripts\dev\cleanup_procurement_orders.py
```

确认清理：

```powershell
.\.venv\Scripts\python.exe scripts\dev\cleanup_procurement_orders.py --confirm
```

Agent 单侧脚本不删除 ERP 主库权威采购订单，也不删除供应商主数据。默认会优先使用根目录 `docker-compose.dev.yml` 的本地 Agent 数据库 `127.0.0.1:15432/agent`。

## 检查命令

后端静态检查：

```powershell
make lint
```

前端检查和构建：

```powershell
cd frontend
npm run lint
npm run build
```

Docker Compose 配置检查：

```powershell
docker compose --file docker-compose.yml config --quiet
```

## 维护说明

- 本 README 只维护快速说明、端口和启动方式；当前架构、角色、状态机和任务卡边界以根目录 `docs/Agent子系统/参考资料` 为准。
- 新增文档前先判断放入根目录 `docs/Agent子系统/参考资料` 还是本地 `docs/Agent子系统/事件记录`；只有确实需要追溯且无法合并到当前文档时，再按根目录文档维护规则处理。
- 若调整端口、启动链路、ERP 嵌入边界、角色入口、skills 或任务流，应同步更新本文件、根目录 `docs/Agent子系统/参考资料` 和相关 API 文档。
- 若重新引入 NX/CAD、刀库或旧制造 demo 能力，应作为新的专项需求处理，不要混入当前 ERP 采购协同主线。
