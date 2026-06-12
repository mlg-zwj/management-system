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

## 当前文档状态

| 文档 | 状态 | 使用方式 |
| --- | --- | --- |
| `docs/deployment/erp_agent_single_folder_deployment.md` | 当前有效 | 作为 ERPsystem + Agent 单文件夹部署、启动和停止的主要依据；执行前仍要核对当前脚本。 |
| `docs/agent_erp_existing_tables_reuse_plan.md` | 当前口径 | 作为 Agent 合入 ERP 时复用 ERP 原表、旁路新增表的项目级边界说明。 |
| `docs/procurement/agent_erp_multi_role_flow_task.md` | 当前主线任务文档 | 作为 ERP 权威采购流程、Agent 协同边界和多角色流转的项目级任务依据；具体实现仍以当前代码为准。 |
| `docs/procurement/purchase_supplier_ai_db_change.md` | 历史执行记录 | 记录 2026-06-05 初版派发表建表和验证结果；后续表结构变化要优先查当前迁移、DO 模型和最新变更记录。 |
| `docs/changes/*.md` | 历史变更记录 | 只说明当日为什么改、改了什么、怎么验证；不要把其中的 `git status`、分支、未提交清单当作当前状态。 |
| `docs/待执行.md` | 待复核草案 | 通用采购查询 Skill 的早期方案，部分能力后续已经实现；继续执行前先核对当前代码和 Agent API 文档。 |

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

## 遗留文档处理规则

- 不直接删除旧文档，先在入口或文档顶部标注状态，说明“当前有效、历史记录、待复核、已废弃”。
- 已废弃但仍有追溯价值的 Agent 文档放 `ruoyi-fastapi-backend/agent/docs/archive/`。
- 根 `docs/changes/` 默认都是历史记录，不需要搬 archive；如某文档方向被撤回，在文档顶部补充状态说明。
- AI 回答当前实现时，必须先查当前代码、接口、数据库或运行状态，再引用历史文档。
