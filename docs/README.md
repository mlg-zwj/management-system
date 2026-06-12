# ERPsystem 文档入口

本目录保存 ERPsystem 项目级文档。Agent 子系统有自己的文档体系，位置在 `ruoyi-fastapi-backend/agent/docs/`。新增文档时先判断层级，再选择保存位置。

## 文档分层

| 文档范围 | 保存位置 | 说明 |
| --- | --- | --- |
| ERPsystem 总览、交付、部署、启动、停止 | `docs/`、`docs/deployment/` | 面向整个合并项目和新电脑部署。 |
| ERP 主系统业务和采购主流程 | `docs/procurement/` | ERP 作为主控系统的采购、数据库和业务方案。 |
| ERP + Agent 集成边界、合并部署、项目级联调 | `docs/`、`docs/changes/`、`docs/procurement/` | 说明两个系统如何一起运行，根文档保留主口径，Agent 细节用链接跳转。 |
| Agent 架构、角色、会话、任务卡、事件、skills、API 契约 | `ruoyi-fastapi-backend/agent/docs/` | Agent 子系统自己的长期文档、事件记录和历史归档。 |

## 根 docs 推荐目录

| 目录或文件 | 用途 |
| --- | --- |
| `docs/README.md` | 当前文档入口和保存规则。 |
| `docs/deployment/` | 单机部署、统一启动、停止、环境准备、交付包说明。 |
| `docs/procurement/` | ERP 采购主流程、ERP 与 Agent 采购协同方案。 |
| `docs/changes/` | ERPsystem 项目级变更记录和跨系统联调记录。 |
| `docs/待执行.md` | 项目级待办。 |
| `docs/agent_erp_existing_tables_reuse_plan.md` | Agent 合入 ERP 时复用原有表的项目级方案。 |

## Agent 文档入口

Agent 文档不要搬到根 `docs/` 下，优先维护它自己的入口：

- `ruoyi-fastapi-backend/agent/docs/README.md`
- `ruoyi-fastapi-backend/agent/docs/reference/AI_AGENT_GUIDE.md`
- `ruoyi-fastapi-backend/agent/docs/reference/PROJECT_FLOW_ARCHITECTURE.md`
- `ruoyi-fastapi-backend/agent/docs/reference/ROLE_CAPABILITY_MATRIX.md`

Agent 文档保存规则：

- 长期有效的架构、角色、API、数据库和业务规则放 `ruoyi-fastapi-backend/agent/docs/reference/`。
- 某次分析、方案、实施、联调、测试经验放 `ruoyi-fastapi-backend/agent/docs/events/YYYY-MM-DD/`。
- 废弃但需要保留上下文的资料放 `ruoyi-fastapi-backend/agent/docs/archive/`。

## 新增文档判断

- 写“整个 ERPsystem 怎么部署、怎么交付、怎么启动”：放 `docs/deployment/`。
- 写“ERP 主系统采购业务、数据库、页面或后端改动”：放 `docs/procurement/` 或 `docs/changes/`。
- 写“ERP 和 Agent 如何对接、统一启动、联调结论”：放根 `docs/`，必要时链接 Agent 细节文档。
- 写“Agent 会话、任务卡、事件、角色、skills、outbox、Agent API”：放 `ruoyi-fastapi-backend/agent/docs/`。

## 命名建议

- 根 `docs/changes/` 推荐：`YYYY-MM-DD_简短英文或拼音主题.md`。
- Agent `docs/events/` 推荐：`YYYY-MM-DD-中文主题.md`。
- 长期入口和参考文档可以使用稳定文件名，例如 `README.md`、`PROJECT_FLOW_ARCHITECTURE.md`。
