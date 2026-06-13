# Agent Docker 部署说明

本文说明 `ruoyi-fastapi-backend/agent` 子系统的独立 Docker Compose 部署方式。它只覆盖 Agent 自身的后端、前端、PostgreSQL、认证 PostgreSQL 和 Redis；ERP 主系统、ERP 反向代理和同域挂载不在本文范围内。

## 服务组成

`docker-compose.yml` 默认启动以下服务：

| 服务 | 镜像/构建 | 宿主端口 |
| --- | --- | --- |
| `backend` | 本目录 `Dockerfile` | `19080` |
| `frontend` | `frontend/Dockerfile` | `19081` |
| `db` | `postgres:16` | `19432` |
| `auth_db` | `postgres:16` | `19433` |
| `redis` | `redis:7` | `19379` |

后端容器启动时会先执行 `alembic upgrade head`，再启动 Uvicorn。上传目录和工作区目录使用 Docker named volumes 持久化：

- `backend-workspaces` -> `/app/data/workspaces`
- `backend-uploads` -> `/app/data/uploads`

## 首次部署

在 `ruoyi-fastapi-backend/agent` 目录执行：

```powershell
Copy-Item .env.example .env
docker compose --file docker-compose.yml up -d --build
```

访问地址：

```text
http://127.0.0.1:19081/chat
```

后端健康检查：

```powershell
Invoke-RestMethod http://127.0.0.1:19080/health
```

查看容器状态：

```powershell
docker compose --file docker-compose.yml ps
```

## 常用命令

重新构建并启动：

```powershell
docker compose --file docker-compose.yml up -d --build
```

查看日志：

```powershell
docker compose --file docker-compose.yml logs -f backend
docker compose --file docker-compose.yml logs -f frontend
```

停止服务但保留数据：

```powershell
docker compose --file docker-compose.yml down
```

删除容器和数据库/上传/工作区 volumes：

```powershell
docker compose --file docker-compose.yml down --volumes --remove-orphans
```

## 环境变量要点

Compose 会读取当前目录 `.env`。容器内数据库、认证库和 Redis 已自动改为服务名访问：

```text
DATABASE_URL=postgresql+asyncpg://agent:agent@db:5432/agent
AUTH_DATABASE_URL=postgresql+asyncpg://agent_auth:agent_auth@auth_db:5432/agent_auth
REDIS_URL=redis://redis:6379/0
```

前端容器通过 Next.js API route 代理访问后端：

```text
AGENT_BACKEND_BASE_URL=http://backend:8000
```

如果 Agent 容器需要访问宿主机上的 ERP 或本地 LLM，不要在 `.env` 中继续使用 `127.0.0.1` 指向宿主机服务，应改为：

```text
PROCUREMENT_BASE_URL=http://host.docker.internal:9099
LOCAL_QWEN_DOCKER_BASE_URL=http://host.docker.internal:8001/v1
```

生产环境必须替换默认密钥和 token：

- `ADMIN_TOKEN`
- `AUTH_SECRET`
- `PROCUREMENT_AI_HANDOFF_SECRET`
- `PROCUREMENT_TOKEN`
- `DEEPSEEK_API_KEY`

## 验证清单

部署后至少确认：

```powershell
docker compose --file docker-compose.yml config --quiet
docker compose --file docker-compose.yml ps
Invoke-RestMethod http://127.0.0.1:19080/health
Invoke-WebRequest http://127.0.0.1:19081/chat -UseBasicParsing
```

正常结果：

- `backend` 和 `frontend` 状态为 `healthy`。
- `/health` 返回 `{"status":"ok"}`。
- `/chat` 返回 HTTP 200。

## 已知注意事项

- 前端生产构建当前在 `next.config.mjs` 中设置了 `typescript.ignoreBuildErrors=true`，用于避免既有 TypeScript 类型错误阻断 Docker 镜像构建；语法和真实打包错误仍会失败。类型问题仍应通过 `cd frontend && npm run typecheck -- --incremental false` 单独治理。
- 如果 `.env` 从本地开发复制而来，`PROCUREMENT_BASE_URL=http://127.0.0.1:9099` 在容器内会指向 Agent 容器自身，不会指向宿主机 ERP。
- PostgreSQL 初始化账号只在数据卷为空时生效。修改 `AGENT_DB_*` 或 `AGENT_AUTH_DB_*` 后，如需重新初始化，必须删除对应 volume。
