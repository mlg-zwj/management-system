# AI Agent 文档向导与经验入口

最后更新：2026-06-12

本文给 AI 新会话在读完 `AGENTS.md` 后使用。它不替代业务文档，只负责告诉新会话“遇到什么问题该读哪里”，避免在 AGENTS 里堆细节。

## 使用原则

- `docs/reference` 记录当前长期有效规则，回答“现在应该怎样工作”。
- `docs/events` 记录某次为什么改、怎么改、验证过什么，回答“这个结论怎么来的”。
- `docs/archive` 保存旧方向和废弃资料，除非追溯历史，不作为当前实现依据。
- `docs/events` 中标注“已撤回、已废弃、旧 demo、不再适用”的文档不能作为实现依据。
- 文档是导航，最终事实要回到当前代码、接口、日志、数据库和运行状态确认。

## 快速阅读路径

| 场景 | 优先阅读 |
|---|---|
| 新功能、架构边界、流程状态机 | `docs/reference/PROJECT_FLOW_ARCHITECTURE.md` |
| 角色、权限、入口、skill、任务卡能力 | `docs/reference/ROLE_CAPABILITY_MATRIX.md` |
| 测试、联调、避免绕路、写结论 | `docs/events/2026-06-08/2026-06-08-testing-lessons-learned.md` |
| ERP 调 Agent 入站接口 | `docs/reference/api/2026-06-08-agent-procurement-integration-api.md` |
| Agent 回调 ERP outbox | `docs/reference/api/2026-06-08-agent-to-erp-callback-api.md` |
| 对话触发采购查询 skill | `docs/reference/api/2026-06-08-agent-procurement-query-skill-api.md` |
| 对话触发 ERP 写操作 action skill | `docs/reference/api/2026-06-08-erp-procurement-action-skills-api.md` |
| 本地 debug 造数和采购联调接口 | `docs/reference/api/2026-06-08-procurement-debug-test-interfaces.md` |
| AI 富消息、InteractionCard、事件重放背景 | `docs/events/2026-06-04/2026-06-04-ai-conversation-interaction-merge-notes.md` |
| 角色入口、待办工作台、长期对话边界 | `docs/events/2026-06-11/2026-06-11-role-entry-workbench-and-persistent-chat-boundary.md` |

## 经验区

### 测试和联调

核心入口：`docs/events/2026-06-08/2026-06-08-testing-lessons-learned.md`

这里保存测试层级、端口先验、ASGITransport、环境变量加载顺序、ERP token、PowerShell 中文 JSON、outbox、反向权限测试、富消息三段验收和结论写法。遇到“测不通”“是不是保存了”“ERP 有没有闭环”时先读它。

### 采购闭环

- 实测记录：`docs/events/2026-06-08/2026-06-08-procurement-live-flow-test-result.md`
- 当前流程规范：`docs/reference/PROJECT_FLOW_ARCHITECTURE.md`
- API 契约：`docs/reference/api`

写采购结论时要区分 Agent 接口级闭环、浏览器体验和 ERP 主库权威验收。

### 身份、角色和入口

- 当前角色能力：`docs/reference/ROLE_CAPABILITY_MATRIX.md`
- ERP 身份权威：`docs/events/2026-06-09/2026-06-09-erp-database-authority-and-embedded-agent-boundary.md`
- ERP 内嵌身份一致：`docs/events/2026-06-09/2026-06-09-erp-embedded-session-context-consistency.md`
- 角色入口边界：`docs/events/2026-06-11/2026-06-11-role-entry-workbench-and-persistent-chat-boundary.md`

涉及登录、供应商身份、超级管理员代看、普通角色权限时，先查这些文档，再查当前代码和接口。

### AI 对话和事件重放

- 整合背景：`docs/events/2026-06-04/2026-06-04-ai-conversation-interaction-merge-notes.md`
- 当前架构：`docs/reference/PROJECT_FLOW_ARCHITECTURE.md`
- 事件索引：`docs/events/README.md`

涉及富消息、reasoning、metrics、ui_actions、InteractionCard、SSE、刷新或重启重放时，先看这些文档，再核对 `session_events` 和前端渲染逻辑。

## 文档维护分工

| 改动类型 | 应更新 |
|---|---|
| 当前架构、流程、状态机、事件、任务卡边界变化 | `docs/reference/PROJECT_FLOW_ARCHITECTURE.md` |
| 角色入口、权限、skill、任务卡能力变化 | `docs/reference/ROLE_CAPABILITY_MATRIX.md` |
| API 路径、字段、状态、回调契约变化 | `docs/reference/api` |
| 某次分析、决策、实施、验证完成 | `docs/events/YYYY-MM-DD/*.md` 和 `docs/events/README.md` |
| 旧方向废弃但需要保留上下文 | `docs/archive` 或在事件文档中标注废弃/仅参考 |

每次重要改动的记录至少说明：为了什么改动、决定的方法是什么、改动涉及的范围、验证结果。
