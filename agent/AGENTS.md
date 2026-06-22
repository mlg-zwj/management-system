# Agent 工作说明

本文件是新会话的启动向导，不承载完整业务细则。默认用中文、简洁、有效的方式工作；结论优先基于当前代码、接口、日志、数据库和运行状态，不只复述 README。

## 工作原则

- 先确认现场，再下结论；回答“有没有保存”“能不能跑”“能不能重放”“登录用什么身份”时必须查当前文件、接口或运行状态。
- 修改前先理解现有代码和文档分层；不要把旧 ERP AI 模块或历史 demo 整包搬进当前主线。
- 本子目录所有未来新对话同样受仓库根目录 `docs/` 全部项目文档约束；处理任何 Agent、ERP 集成、部署、接口或验收改动前，必须先回到根 `docs/` 读取入口、维护流程和相关专题文档。
- 工作区可能有用户未提交改动；不要回退、覆盖或整理无关改动。
- 做出修改后，回复必须说明：为了什么改动、决定的方法是什么、改动涉及的范围、验证结果。
- 需要写 Agent 长期规则时放到仓库根目录 `docs/Agent子系统/参考资料`；需要记录某次分析、决策、实施或验证时放到本地 `docs/Agent子系统/事件记录/YYYY-MM-DD`；确需追溯但无法合并到当前文档时，再按根目录文档维护规则处理。

## 项目速览

- 定位：Agent 是深度内嵌 ERP 的采购 AI 对话协同层，不是 ERP 主系统，也不是独立门户。
- 系统关系：ERP 负责登录、组织、角色、供应商身份、采购主数据和主业务状态；Agent 负责对话、任务卡、事件日志、协同状态投影和 outbox 回调 ERP。
- 后端技术栈：Python 3.10+、FastAPI、Uvicorn、SQLAlchemy asyncio、asyncpg、Alembic、Redis、LangGraph、Pydantic。
- 前端技术栈：Next.js、React、TypeScript、Zustand、lucide-react、Playwright。
- 基础设施：默认由 ERPsystem 根目录 `docker-compose.dev.yml` 启动 PostgreSQL 和 Redis；本地后端优先使用项目 `.venv`。
- AI/ERP 集成：LLM provider 通过环境变量配置；ERP 联动以 ERP token、ERP `/getInfo`、ERP 入站接口和 Agent outbox callback 为主要边界。

## 项目入口

- 项目根目录：`D:\lutonglin\Desktop\ERPsystem\agent`
- 后端：`backend/app`
- 前端：`frontend/src`
- 文档：仓库根目录 `docs/Agent子系统`
- 后端默认端口：`19080`
- 前端正式本地端口：`19081`
- 真实会话、登录、事件重放验证默认使用：
  - 前端：`http://localhost:19081`
  - 后端：`http://127.0.0.1:19080`

常用启动顺序优先使用仓库根目录统一脚本：

1. 在 `D:\lutonglin\Desktop\ERPsystem` 执行 `.\start_all.ps1`
2. 用 `.\scripts\check_runtime.ps1` 验证 `19080/19081/15432/16379`
3. 只调试 Agent 子系统时，再在 `agent/` 下单独执行 Alembic、Uvicorn 或 Next 命令

如果 `uv` 缓存权限异常，优先用项目 `.venv` 的 Python 执行后端命令。

## 文档阅读入口

新会话先读入口文档，再按任务读取专题文档：

1. `../docs/Agent子系统/参考资料/2026-06-17_AI_Agent文档向导与经验入口.md`：AI 工作文档向导、经验区入口和按任务选文档的方法。
2. `../docs/Agent子系统/参考资料/2026-06-12_Agent项目流程架构说明.md`：当前架构、ERP/Agent 边界、流程、状态机、事件和新功能开发规则。
3. `../docs/Agent子系统/参考资料/2026-06-12_角色能力矩阵.md`：角色能力、权限来源、skill、任务卡和错误展示边界。
4. `../docs/Agent子系统/README.md`、`../docs/Agent子系统/参考资料/README.md`：Agent 正式文档索引。
5. 本地 `../docs/Agent子系统/事件记录/`：测试经验、联调避坑和阶段性记录，默认不上传云端。

不要在 AGENTS.md 里重复维护细粒度业务规则；身份、角色入口、富消息重放、采购状态机、接口字段等以 `../docs/Agent子系统/参考资料` 和相关事件文档为准。

## 常用验证入口

回答现场状态前优先检查：

- 后端健康：`GET http://127.0.0.1:19080/health`
- 前端页：`http://localhost:19081`
- 事件快照：`GET /api/sessions/{session_id}/events/snapshot`
- 会话状态：`GET /api/sessions/{session_id}`
- 前端类型检查：在 `frontend` 下执行 `tsc --noEmit --incremental false`

采购或 ERP 联调类结论要说清楚测试层级：单元测试、Agent 接口级闭环、浏览器任务卡验收、ERP 主库权威验收不是一回事。详细避坑看本地 `../docs/Agent子系统/事件记录/`。

## 项目边界提醒

Agent 是采购 AI 对话协同项目，不是 ERP 主系统。ERP 旧 AI 模块、旧临时 demo、旧接口文档只能作为参考来源；当前架构和业务口径以 `../docs/Agent子系统/参考资料/2026-06-12_Agent项目流程架构说明.md` 为准。
