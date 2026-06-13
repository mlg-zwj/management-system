# Platform1 新版 README

Platform1 是一个前后端分离的 AI 对话工作台。当前代码同时包含通用聊天、用户认证、会话管理、文件上传、SSE 事件流，以及基于 Excel/CSV 文件触发的采购流程编排能力。

原始 `README.md` 未被修改；本文档是独立新增版本。

## 功能概览

- 通用 AI 聊天：通过后端 LLM Adapter 接入 DeepSeek 或本地 Qwen 兼容接口。
- 用户认证：支持注册、登录、当前用户查询、管理员查看和调整用户状态。
- 会话管理：支持创建、读取、删除会话，并把会话状态持久化到 PostgreSQL。
- 文件上传：支持普通附件、采购文件，以及 DXF/DWG/PRT 等源文件归档。
- SSE 事件流：会话创建、消息、文件上传、工作流状态等事件可实时推送到前端。
- 采购流程：识别采购意图并结合 Excel/CSV 附件调用外部采购网关，支持收货点选择、供应商确认和询价回复。
- 本地启动脚本：Windows 下可用 `toggle_services.bat` 一键启动或停止前端、后端和基础设施。

## 技术栈

| 层级 | 技术 |
| --- | --- |
| Backend | FastAPI, SQLAlchemy Async, Alembic, Pydantic Settings, structlog |
| Frontend | Next.js, React, TypeScript, Zustand, lucide-react |
| 工作流 | LangGraph |
| LLM | DeepSeek API 或 OpenAI-compatible local Qwen endpoint |
| 基础设施 | PostgreSQL 16, 独立认证 PostgreSQL 16, Redis 7 |
| 包管理 | Python `uv`, npm |

## 目录结构

```text
backend/
  app/
    agent/          对话和采购意图分发
    auth/           Token 认证
    auth_db/        认证库模型和初始化
    db/             主库模型和 Alembic 迁移
    events/         标准事件和 SSE 格式化
    llm/            LLM Adapter
    routers/        FastAPI API 路由
    services/       会话、文件、用户、审计、事件等服务
    workflow/       采购工作流
frontend/
  src/
    app/            Next.js 页面
    components/     应用组件
    lib/            API、认证、本地设置等工具
    stores/         Zustand 状态
scripts/startup/    Windows 启停和缓存清理脚本
data/               本地运行数据和示例诊断数据
logs/               本地启动日志
```

## 默认端口

| 服务 | 默认地址 |
| --- | --- |
| Frontend | `http://127.0.0.1:19081` |
| Backend | `http://127.0.0.1:19080` |
| Main PostgreSQL | `localhost:19432` |
| Auth PostgreSQL | `localhost:19433` |
| Redis | `localhost:19379` |

## 环境要求

- Windows PowerShell
- Python 3.10+
- Docker Desktop
- Node.js 和 npm
- Python 包管理器 `uv`

安装 `uv`：

```powershell
python -m pip install --user uv
```

## 快速启动

首次启动前准备环境文件：

```powershell
Copy-Item .env.example .env
```

然后编辑 `.env`，至少确认以下配置：

```env
DEEPSEEK_API_KEY=<your-deepseek-api-key>
AUTH_SECRET=<change-this-in-real-use>
ADMIN_TOKEN=<change-this-admin-token>
PROCUREMENT_BASE_URL=<optional-procurement-gateway-url>
PROCUREMENT_TOKEN=<optional-procurement-token>
```

一键启动或停止：

```powershell
.\toggle_services.bat
```

启动成功后访问：

```text
http://127.0.0.1:19081/chat
```

脚本会自动执行：

- 创建 `.env`，如果文件不存在。
- 启动 `db`、`auth_db`、`redis`。
- 创建 Python 虚拟环境并同步依赖。
- 执行 Alembic 数据库迁移。
- 启动 FastAPI 后端和 Next.js 前端。
- 写入运行日志到 `logs/`，写入 PID 到 `.runtime/`。

## 手动启动

启动基础设施：

```powershell
docker compose up -d db auth_db redis
```

安装后端依赖并迁移数据库：

```powershell
python -m uv sync
python -m uv run alembic upgrade head
```

启动后端：

```powershell
python -m uv run uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 19080
```

安装并启动前端：

```powershell
cd frontend
npm install
$env:NEXT_PUBLIC_API_BASE="http://127.0.0.1:19080"
npm run dev -- --hostname 127.0.0.1 --port 19081
```

## 常用配置

主要配置来自 `.env`，由 `backend/app/config/settings.py` 读取。

| 变量 | 说明 |
| --- | --- |
| `DATABASE_URL` | 主业务库连接 |
| `AUTH_DATABASE_URL` | 用户认证库连接 |
| `REDIS_URL` | Redis 连接 |
| `WORKSPACE_ROOT` | 会话文件工作区根目录 |
| `UPLOAD_ROOT` | 上传目录 |
| `CORS_ORIGINS` | 前端允许访问后端的来源 |
| `ADMIN_TOKEN` | 管理员接口使用的 `x-admin-token` |
| `AUTH_SECRET` | 访问令牌签名密钥 |
| `LLM_PROVIDER` | `deepseek`、`local_qwen` 或 mock 类实现 |
| `DEEPSEEK_API_KEY` | DeepSeek API Key |
| `LOCAL_QWEN_BASE_URL` | 本地 OpenAI-compatible Qwen 服务地址 |
| `PROCUREMENT_BASE_URL` | 外部采购网关地址 |
| `PROCUREMENT_TOKEN` | 外部采购系统 Token |
| `PROCUREMENT_SHEET_TYPE` | 采购文件 sheet 类型，默认 `steel_plate` |
| `PROCUREMENT_SUPPLIER_INQUIRY_WEBHOOK_URL` | 可选，供应商询价 webhook |
| `MAX_UPLOAD_SIZE_BYTES` | 单文件最大上传大小 |

不要把真实 API Key、管理员 Token 或生产密钥提交到仓库。

## 主要页面

| 页面 | 说明 |
| --- | --- |
| `/` | 根据本地设置跳转到最近会话或新会话 |
| `/chat` | 新建聊天入口，支持上传 Excel/CSV |
| `/session/[id]` | 会话对话页 |
| `/session/[id]/events` | 会话事件查看页 |
| `/login` | 登录 |
| `/register` | 注册 |
| `/settings` | 本地设置和管理员用户管理 |

## API 摘要

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/health` | 后端健康检查 |
| `POST` | `/api/auth/register` | 注册 |
| `POST` | `/api/auth/login` | 登录 |
| `GET` | `/api/auth/me` | 当前用户 |
| `GET` | `/api/auth/users` | 管理员列出用户 |
| `PATCH` | `/api/auth/users/{user_id}` | 管理员更新用户状态或角色 |
| `POST` | `/api/sessions` | 创建会话 |
| `GET` | `/api/sessions/{session_id}` | 获取会话 |
| `DELETE` | `/api/sessions/{session_id}` | 删除会话和工作区 |
| `POST` | `/api/sessions/{session_id}/messages` | 发送消息 |
| `POST` | `/api/sessions/{session_id}/files` | 上传会话文件 |
| `GET` | `/api/sessions/{session_id}/events` | SSE 事件流 |
| `GET` | `/api/sessions/{session_id}/events/snapshot` | 事件快照 |
| `POST` | `/api/sessions/{session_id}/procurement/receive-sites` | 提交采购收货点选择 |
| `POST` | `/api/sessions/{session_id}/procurement/supplier-response` | 提交供应商确认 |
| `GET` | `/api/procurement/supplier-inquiries/{inquiry_id}` | 查看供应商询价 |
| `POST` | `/api/procurement/supplier-inquiries/{inquiry_id}/reply` | 供应商询价回复 |

更细的接口字段可参考仓库中的 `接口文档.md`。

## 采购流程说明

后端会在用户消息包含采购相关意图时尝试进入采购流程，例如“采购”、“下单”、“purchase”、“procurement”等关键词。

触发采购流程需要同时满足：

- 当前消息或会话最新文件包含 `.xls`、`.xlsx` 或 `.csv`。
- 后端可以取得采购系统 Token，来源为 `PROCUREMENT_TOKEN` 或当前请求的 Bearer Token。
- `PROCUREMENT_BASE_URL` 指向真实外部采购网关。

采购工作流会调用外部网关的设计上传、AI 检查、导入确认、审批、拆单、采购决策和订单创建等接口。流程中如果需要人工输入，会暂停并通过会话状态和 SSE 事件要求前端补充：

- 收货点选择：提交到 `/api/sessions/{session_id}/procurement/receive-sites`。
- 供应商确认：提交到 `/api/sessions/{session_id}/procurement/supplier-response`。
- 供应商外部回复：提交到 `/api/procurement/supplier-inquiries/{inquiry_id}/reply`。

## 检查和构建

后端 lint：

```powershell
python -m uv run ruff check backend
```

前端类型检查：

```powershell
cd frontend
npm run typecheck
```

前端构建：

```powershell
cd frontend
npm run build
```

Docker Compose 配置检查：

```powershell
docker compose --file docker-compose.yml config --quiet
```

## 运维提示

- 本地日志位于 `logs/`。
- 本地进程 PID 位于 `.runtime/`。
- `scripts/startup/toggle_services.ps1 -Action status` 可查看当前服务状态。
- `scripts/startup/toggle_services.ps1 -Action start` 只启动服务。
- `scripts/startup/toggle_services.ps1 -Action stop` 只停止服务。
- 数据库迁移文件位于 `backend/app/db/migrations/versions/`。
- 前端 API 基地址默认是 `http://127.0.0.1:19080`，可通过 `NEXT_PUBLIC_API_BASE` 覆盖。

