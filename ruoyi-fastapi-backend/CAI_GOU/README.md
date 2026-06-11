# Platform1

Platform1 是一个普通 AI 聊天项目。当前版本已从旧 Agent 类项目中收缩出来，只保留通用对话、账号、会话、SSE 消息流、基础文件归槽和 YAML 解析能力，不再包含 workflow、skills、刀库管理、NX/CAD 脚本执行、审批流或右侧执行状态栏。

## 项目定位

Platform1 的目标是提供一套干净的 AI 聊天项目底座：

- 前端提供聊天、登录、注册、会话历史和设置页。
- 后端负责账号、会话、消息、SSE 事件和 LLM 调用。
- 基础设施只包含 PostgreSQL、认证 PostgreSQL 和 Redis。
- YAML 解析作为普通工具能力保留，用于读取配置类 YAML 文件。

## 当前能力

- 普通 AI 闲聊与流式回复
- 用户登录、注册和后台用户管理
- 会话创建、会话恢复、历史消息读取和会话删除
- SSE 事件推送
- 基础文件上传归槽，供普通附件能力后续复用
- 通用 YAML 文件加载与目录扫描
- Docker Compose 本地基础设施
- Windows 一键启动脚本

## 不包含内容

- workflow / LangGraph 执行引擎
- local skills / SkillAdapter / 脚本执行
- 刀具库、加工参数库、NX/CAD worker
- MCP、MinIO、审批流、产物管理
- 前端右侧执行面板和工作流状态视图

## 技术栈

- Backend: FastAPI，入口 `backend/app/main.py`
- Frontend: Next.js，目录 `frontend/`
- Python 管理: `uv`
- 数据库: PostgreSQL 16
- 认证库: 独立 PostgreSQL 16
- 缓存和会话状态: Redis 7
- ORM / 迁移: SQLAlchemy Async + Alembic
- 配置: `.env` + Pydantic Settings
- 日志: structlog JSON 日志

## 目录结构

```text
backend/
  app/
    agent/        普通聊天编排
    routers/      FastAPI 路由
    services/     会话、事件、文件、用户等服务
    db/           数据模型和迁移
    llm/          LLM 适配器
    yaml_parser.py
frontend/
  src/
    app/          Next.js 页面
    components/   页面组件
    lib/          API、认证、本地设置
    stores/       前端状态
scripts/startup/  Windows 启动与缓存清理脚本
docker-compose.yml
pyproject.toml
```

## 默认端口

Platform1 使用 `19xxx` 端口段，避免和旧 Agent 项目的 `18xxx` 端口冲突。

| 服务 | 端口 |
| --- | --- |
| Backend | `19080` |
| Frontend | `19081` |
| Main Postgres | `19432` |
| Auth Postgres | `19433` |
| Redis | `19379` |

## 本地启动

首次准备：

```powershell
python -m pip install --user uv
python -m uv sync
Copy-Item .env.example .env
cd frontend
npm install
cd ..
```

一键启动：

```powershell
.\toggle_services.bat
```

启动后访问：

```text
http://127.0.0.1:19081/chat
```

同一局域网内的其他设备可访问：

```text
http://本机局域网IP:19081/chat
```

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
docker compose up -d db auth_db redis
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

- `PLATFORM1_BACKEND_PORT=19080`
- `PLATFORM1_FRONTEND_PORT=19081`
- `DATABASE_URL=postgresql+asyncpg://platform1:platform1@localhost:19432/platform1`
- `AUTH_DATABASE_URL=postgresql+asyncpg://platform1_auth:platform1_auth@localhost:19433/platform1_auth`
- `REDIS_URL=redis://localhost:19379/0`
- `CORS_ORIGINS=http://127.0.0.1:19081,http://localhost:19081`
- `CORS_ORIGIN_REGEX=^http://...:19081$`，默认允许本机和常见局域网地址访问后端
- `LLM_PROVIDER=deepseek`
- `DEEPSEEK_API_KEY=`

### 本地数据库初始化

PostgreSQL 容器只会在数据卷为空时读取 `POSTGRES_USER`、`POSTGRES_PASSWORD` 和
`POSTGRES_DB` 初始化账号和数据库。`docker-compose.yml` 会从 `.env` 中的
`PLATFORM1_DB_*` 和 `PLATFORM1_AUTH_DB_*` 生成这三项配置。

如果修改了本地数据库账号、密码或库名，需要同步确认：

- `DATABASE_URL`
- `AUTH_DATABASE_URL`
- `PLATFORM1_DB_USER`
- `PLATFORM1_DB_PASSWORD`
- `PLATFORM1_DB_NAME`
- `PLATFORM1_AUTH_DB_USER`
- `PLATFORM1_AUTH_DB_PASSWORD`
- `PLATFORM1_AUTH_DB_NAME`

若旧容器已经用不同账号初始化过，单纯重启容器不会生效；需要删除当前项目的数据库
volume 后重建：

```powershell
docker compose down --volumes --remove-orphans
docker compose up -d db auth_db redis
python -m uv run alembic upgrade head
```

默认 LLM 使用 `LLM_PROVIDER=deepseek`。本地可以把 `DEEPSEEK_API_KEY` 放在用户环境
变量中；如果 `.env` 中没有覆盖该变量，后端启动时会读取用户环境变量。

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

- 当前仓库只保留根目录 `README.md` 作为项目说明。
- 新增文档前先确认是否确实需要，避免重新积累旧项目文档。
- 若调整端口、启动链路或项目边界，应同步更新本文件和 `.env.example`。
- 若重新引入 workflow、skills、NX/CAD 或刀库能力，应作为新的专项需求处理，不要混入普通聊天主线。
