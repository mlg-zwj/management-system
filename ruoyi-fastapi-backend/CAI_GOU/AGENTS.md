# CAI_GOU Agent 工作说明

本文件是新会话的启动向导，不承载完整业务细则。默认用中文、简洁、有效的方式工作；结论优先基于当前代码、接口、日志、数据库和运行状态，不只复述 README。

## 工作原则

- 先确认现场，再下结论；回答“有没有保存”“能不能跑”“能不能重放”“登录用什么身份”时必须查当前文件、接口或运行状态。
- 修改前先理解现有代码和文档分层；不要把旧 ERP AI 模块或历史 demo 整包搬进当前主线。
- 工作区可能有用户未提交改动；不要回退、覆盖或整理无关改动。
- 做出修改后，回复必须说明：为了什么改动、决定的方法是什么、改动涉及的范围、验证结果。
- 需要写长期规则时放到 `docs/reference`；需要记录某次分析、决策、实施或验证时放到 `docs/events/YYYY-MM-DD`；废弃但要保留上下文的资料放到 `docs/archive`。

## 项目速览

- 定位：CAI_GOU 是深度内嵌 ERP 的采购 AI 对话协同层，不是 ERP 主系统，也不是独立门户。
- 系统关系：ERP 负责登录、组织、角色、供应商身份、采购主数据和主业务状态；CAI_GOU 负责对话、任务卡、事件日志、协同状态投影和 outbox 回调 ERP。
- 后端技术栈：Python 3.10+、FastAPI、Uvicorn、SQLAlchemy asyncio、asyncpg、Alembic、Redis、LangGraph、Pydantic。
- 前端技术栈：Next.js、React、TypeScript、Zustand、lucide-react、Playwright。
- 基础设施：Docker Compose 启动 PostgreSQL 主库、auth_db 和 Redis；本地后端优先使用项目 `.venv`。
- AI/ERP 集成：LLM provider 通过环境变量配置；ERP 联动以 ERP token、ERP `/getInfo`、ERP 入站接口和 Agent outbox callback 为主要边界。

## 项目入口

- 项目根目录：`D:\lutonglin\Desktop\ERPsystem\ruoyi-fastapi-backend\CAI_GOU`
- 后端：`backend/app`
- 前端：`frontend/src`
- 文档：`docs`
- 后端默认端口：`19080`
- 前端正式本地端口：`19081`
- 真实会话、登录、事件重放验证默认使用：
  - 前端：`http://localhost:19081`
  - 后端：`http://127.0.0.1:19080`

常用启动顺序：

1. `docker compose up -d db auth_db redis`
2. `.\.venv\Scripts\python.exe -m alembic upgrade head`
3. `.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 0.0.0.0 --port 19080`
4. 在 `frontend` 下启动 Next：`npm run dev -- -H 0.0.0.0 -p 19081`

如果 `uv` 缓存权限异常，优先用项目 `.venv` 的 Python 执行后端命令。

## 文档阅读入口

新会话先读入口文档，再按任务读取专题文档：

1. `docs/reference/AI_AGENT_GUIDE.md`：AI 工作文档向导、经验区入口和按任务选文档的方法。
2. `docs/reference/PROJECT_FLOW_ARCHITECTURE.md`：当前架构、ERP/CAI_GOU 边界、流程、状态机、事件和新功能开发规则。
3. `docs/reference/ROLE_CAPABILITY_MATRIX.md`：角色能力、权限来源、skill、任务卡和错误展示边界。
4. `docs/README.md`、`docs/events/README.md`：正式文档索引和最近事件记录。
5. `docs/events/2026-06-08/2026-06-08-testing-lessons-learned.md`：测试经验、联调避坑和结论边界。

不要在 AGENTS.md 里重复维护细粒度业务规则；身份、角色入口、富消息重放、采购状态机、接口字段等以 `docs/reference` 和相关事件文档为准。

## 常用验证入口

回答现场状态前优先检查：

- 后端健康：`GET http://127.0.0.1:19080/health`
- 前端页：`http://localhost:19081`
- 事件快照：`GET /api/sessions/{session_id}/events/snapshot`
- 会话状态：`GET /api/sessions/{session_id}`
- 前端类型检查：在 `frontend` 下执行 `tsc --noEmit --incremental false`

采购或 ERP 联调类结论要说清楚测试层级：单元测试、CAI_GOU 接口级闭环、浏览器任务卡验收、ERP 主库权威验收不是一回事。详细避坑看 `docs/events/2026-06-08/2026-06-08-testing-lessons-learned.md`。

## 项目边界提醒

CAI_GOU 是采购 AI 对话协同项目，不是 ERP 主系统。ERP 旧 AI 模块、旧临时 demo、旧接口文档只能作为参考来源；当前架构和业务口径以 `docs/reference/PROJECT_FLOW_ARCHITECTURE.md` 为准。
