# management-system 项目说明

更新时间：2026-06-04

本仓库当前不是单一的上游 RuoYi 模板，而是一个本地管理系统工作区，主要包含两套业务项目：

- `ruoyi-fastapi-backend` / `ruoyi-fastapi-frontend`：基于 RuoYi-Vue3-FastAPI 改造的模具项目管理系统。
- `aiduihua-wujin-danduihua`：多供应商采购 AI 后端服务，使用 FastAPI + PostgreSQL + Redis；浏览器界面由主项目 `ruoyi-fastapi-frontend` 承载。

根目录还包含本地启动脚本、Docker Compose 配置、导入/清理脚本、输入输出目录和日志目录。

## README 状态

| 文件 | 当前状态 |
| --- | --- |
| `README.md` | 已更新为当前工作区总览。 |
| `aiduihua-wujin-danduihua/README.md` | 已同步多供应商采购 AI 后端 API 服务的当前端口、启动脚本和接口文档。 |
| `ruoyi-fastapi-backend/contract_toolkit/README.md` | 已同步合同工具包当前模块、依赖和用法。 |
| `ruoyi-fastapi-backend/alembic/README` | Alembic 自动生成说明，内容仍与当前异步迁移配置一致，未修改。 |

## 目录结构

```text
management-system/
  ruoyi-fastapi-backend/       RuoYi FastAPI 后端
  ruoyi-fastapi-frontend/      RuoYi Vue3/Vite 前端
  aiduihua-wujin-danduihua/    多供应商采购 AI 后端 API 服务
  scripts/                     根目录辅助脚本
  input/                       导入或处理输入目录
  output/                      输出目录
  uploads/                     上传文件目录
  logs/                        日志目录
  docker-compose.my.yml        RuoYi MySQL 版 Docker Compose
  docker-compose.pg.yml        RuoYi PostgreSQL 版 Docker Compose
  0.redis_start.bat            本地 Redis 启动脚本，路径依赖 D:\redis
  1.backend_start.bat          RuoYi 后端启动脚本
  2.frontend_start.bat         RuoYi 前端启动脚本
  3.import_sql.bat             数据导入脚本
  4.work_order_db_bridge_listener.bat
  5.clear_pg_tables.bat        PostgreSQL 业务表清理脚本
```

## RuoYi 模具项目管理系统

### 技术栈

- 后端：FastAPI、SQLAlchemy、PostgreSQL/MySQL、Redis、JWT、AI 模块。
- 前端：Vue 3、Vite、Element Plus、Pinia、Axios。
- 当前前端包名：`vfadmin`，版本：`1.9.0`。

### 本地启动

后端脚本：

```bat
1.backend_start.bat
```

脚本逻辑：

```bat
call conda activate demo5
cd ruoyi-fastapi-backend
python app.py --env=dev
```

前端脚本：

```bat
2.frontend_start.bat
```

脚本逻辑：

```bat
cd ruoyi-fastapi-frontend
npm run dev
```

开发环境关键配置：

| 项目 | 当前值 |
| --- | --- |
| 后端配置文件 | `ruoyi-fastapi-backend/.env.dev` |
| 后端 root path | `/dev-api` |
| 后端端口 | `9099` |
| 前端配置文件 | `ruoyi-fastapi-frontend/.env.development` |
| 前端 API 前缀 | `/dev-api` |
| 前端标题 | `模具项目管理系统` |

### Docker Compose

PostgreSQL 版本：

```powershell
docker compose -f docker-compose.pg.yml up -d --build
```

MySQL 版本：

```powershell
docker compose -f docker-compose.my.yml up -d --build
```

Docker 端口：

| 服务 | PostgreSQL 版 | MySQL 版 |
| --- | --- | --- |
| 前端 Nginx | `12580:80` | `12580:80` |
| 后端 FastAPI | `19099:9099` | `19099:9099` |
| 数据库 | `15432:5432` | `13306:3306` |
| Redis | `16379:6379` | `16379:6379` |

## 多供应商采购 AI 验收系统

项目路径：

```text
aiduihua-wujin-danduihua/
```

主要入口：

| 服务 | 地址 |
| --- | --- |
| 后端 API | `http://127.0.0.1:19080` |
| 后端健康检查 | `http://127.0.0.1:19080/health` |
| 供应商列表检查 | `http://127.0.0.1:19080/api/procurement/suppliers` |

启动：

```powershell
cd aiduihua-wujin-danduihua
.\start_project.bat
```

该脚本会：

- 从 `.env` 或 `.env.example` 读取端口配置。
- 启动 Docker 依赖：`db`、`auth_db`、`redis`。
- 自动执行 Alembic 迁移。
- 启动后端 `127.0.0.1:19080`。
- 不启动子项目前端；采购 AI 浏览器界面由主项目 `ruoyi-fastapi-frontend` 承载。

更多说明见：

- `aiduihua-wujin-danduihua/README.md`
- `aiduihua-wujin-danduihua/docs/backend_api.md`

## 合同工具包

路径：

```text
ruoyi-fastapi-backend/contract_toolkit/
```

这是一个可独立复用的 Python 工具包，包含：

- `EmailSender`：SMTP 邮件发送。
- `DocxFiller`：DOCX 模板填充。
- `PdfConverter`：DOCX 转 PDF。

详细说明见：

```text
ruoyi-fastapi-backend/contract_toolkit/README.md
```

## 常用维护命令

RuoYi 前端：

```powershell
cd ruoyi-fastapi-frontend
npm run dev
npm run build:prod
```

RuoYi 后端：

```powershell
cd ruoyi-fastapi-backend
python app.py --env=dev
```

采购 AI 子项目：

```powershell
cd aiduihua-wujin-danduihua
.\start_project.bat
.\toggle_services.bat
```

## 注意事项

- 根目录 `package.json` 是本地 Codex Desktop 相关元数据，不是业务系统启动入口。
- `0.redis_start.bat` 固定使用 `D:\redis`，如果 Redis 安装路径不同，需要先调整脚本或手动启动 Redis。
- `5.clear_pg_tables.bat` 会清理 PostgreSQL 业务数据，执行前会要求输入 `YES` 确认。
- 修改端口、入口 URL、启动脚本或采购 AI 验收流程时，应同步更新对应 README。
