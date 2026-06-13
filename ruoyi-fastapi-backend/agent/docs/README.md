# Agent 文档目录

本目录只保留正式项目文档。固定入口、API 契约和 AI 向导类文档可继续使用稳定英文文件名；面向人工阅读的分析报告、修改报告和方案记录优先使用“日期-中文主题”命名，便于在资源管理器和索引中直接识别内容。

## 命名规则

事件报告推荐：

```text
YYYY-MM-DD-中文主题.md
```

固定参考、API 契约和 AI 启动入口可保留英文 slug。

示例：

```text
2026-06-11-仓库AI对话查询修改报告.md
2026-06-08-agent-procurement-integration-api.md
```

## 目录结构

| 目录 | 用途 |
|---|---|
| [events](events/README.md) | 按日期沉淀的分析、方案、实施记录、联调结果和测试经验 |
| [reference](reference/README.md) | 长期有效的 API、数据库、业务参考资料 |
| [archive](archive/README.md) | 历史 README、旧接口文档和不再作为主线维护的资料 |

`docs/learning/` 是个人学习笔记目录，已加入 git 排除，不再作为正式项目文档维护。

## 文档状态

| 文档或目录 | 状态 | 使用方式 |
|---|---|---|
| [reference/AI_AGENT_GUIDE.md](reference/AI_AGENT_GUIDE.md) | 当前入口 | AI 新会话优先阅读，用于判断该读哪些文档。 |
| [reference/PROJECT_FLOW_ARCHITECTURE.md](reference/PROJECT_FLOW_ARCHITECTURE.md) | 当前权威 | 当前项目定位、ERP/Agent 边界、流程状态机和新功能开发规范。 |
| [reference/ROLE_CAPABILITY_MATRIX.md](reference/ROLE_CAPABILITY_MATRIX.md) | 当前权威 | 当前角色开放、试运行、暂停和预留能力，以这里为角色边界主依据。 |
| [reference/api](reference/api) | 当前契约 | ERP 调 Agent、Agent 回调 ERP、query skill、action skill 和 debug 接口的长期契约。 |
| [events](events/README.md) | 历史证据 | 说明某次为什么改、怎么改、验证过什么；不能替代当前代码和 reference。 |
| [archive](archive/README.md) | 已归档 | 旧 README、旧接口和已废弃 demo，只能追溯背景。 |
| `docs/learning/` | 个人学习笔记 | 不作为正式项目文档维护，不作为当前实现依据。 |

## 遗留或仅参考文档

以下内容容易误导后续 AI，需要按状态使用：

| 文档 | 状态 | 说明 |
|---|---|---|
| [archive/2026-06-04-interface-doc-archive.md](archive/2026-06-04-interface-doc-archive.md) | 已废弃 | 临时 demo 接口文档，当前不再由 Agent 编排 ERP 上传、审批、拆单、决策和订单生成。 |
| [archive/2026-06-04-platform1-readme-new-archive.md](archive/2026-06-04-platform1-readme-new-archive.md) | 已归档 | 旧版 README 草稿，不作为当前启动、部署或架构依据。 |
| [events/2026-06-08/2026-06-08-供应商报价后自动提交方案撤回记录.md](events/2026-06-08/2026-06-08-供应商报价后自动提交方案撤回记录.md) | 已撤回方案 | 供应商提交报价后不再立即提交 ERP，比价由采购截单或到期统一触发。 |
| [events/2026-06-04/2026-06-04-ai-conversation-interaction-merge-notes.md](events/2026-06-04/2026-06-04-ai-conversation-interaction-merge-notes.md) | 历史吸收记录 | 只用于理解从 ERP 旧 AI 对话吸收了哪些交互，不代表当前正式页面内容。 |
| [events/2026-06-11/2026-06-11-仓库AI对话查询修改报告.md](events/2026-06-11/2026-06-11-仓库AI对话查询修改报告.md) | 历史修改记录 | 仓库角色当前在角色矩阵里仍属于暂停/预留边界，不能据此默认开放仓库工作台能力。 |

## 当前推荐阅读顺序

1. [AI_AGENT_GUIDE.md](reference/AI_AGENT_GUIDE.md)：AI 新会话文档向导、经验区入口和按任务选文档的方法。
2. [PROJECT_FLOW_ARCHITECTURE.md](reference/PROJECT_FLOW_ARCHITECTURE.md)：当前项目定位、流程架构、角色会话、状态机、事件和新功能开发规范。
3. [ROLE_CAPABILITY_MATRIX.md](reference/ROLE_CAPABILITY_MATRIX.md)：各角色当前能力、暂停/预留范围和错误展示 AI 润色边界。
4. [2026-06-11-role-entry-workbench-and-persistent-chat-boundary.md](events/2026-06-11/2026-06-11-role-entry-workbench-and-persistent-chat-boundary.md)：角色入口、待办工作台和长期角色对话的边界修正。
5. [2026-06-08-多角色职责识别待办路由落实方案.md](events/2026-06-08/2026-06-08-多角色职责识别待办路由落实方案.md)：多角色职责识别、责任路由和统一待办落实方案。
6. [2026-06-08-采购Agent角色模板分阶段落地计划.md](events/2026-06-08/2026-06-08-采购Agent角色模板分阶段落地计划.md)：11 个 ERP 角色在 Agent 侧分阶段启用、保留和后续分派计划。
7. [2026-06-08-procurement-live-flow-test-result.md](events/2026-06-08/2026-06-08-procurement-live-flow-test-result.md)：询价、报价、ERP award、正式接单、跟单异常闭环实测。
8. [2026-06-08-testing-lessons-learned.md](events/2026-06-08/2026-06-08-testing-lessons-learned.md)：联调测试经验和避坑记录。
9. [2026-06-08-agent-procurement-integration-api.md](reference/api/2026-06-08-agent-procurement-integration-api.md)：ERP 调 Agent 入站接口和状态流转。
10. [2026-06-08-agent-to-erp-callback-api.md](reference/api/2026-06-08-agent-to-erp-callback-api.md)：Agent outbox 回调 ERP 的接口契约。
11. [2026-06-08-procurement-debug-test-interfaces.md](reference/api/2026-06-08-procurement-debug-test-interfaces.md)：本地人工造数和采购联调 debug 接口。

## 当前采购接口实现状态

- ERP 调 Agent：已实现 `POST /api/external/procurement-orders` 和 `POST /api/external/procurement-orders/{id}/award`。
- 采购员任务投影：已实现 `POST /api/external/procurement-intake-tasks`，采购主管审批后的任务可进入采购员常驻对话，再由任务卡发布供应商询价。
- Agent 侧登录边界：正式身份、账户、部门、角色和供应商身份以 ERP 数据库为权威；Agent 深度内嵌 ERP，通过 ERP token 调 `/getInfo` 校验身份，本地 Agent 账号仅保留为开发调试和历史兼容。
- 报价提交 ERP：供应商在 Agent 任务卡提交报价后只保存报价；采购员主动截单或询价窗口到期后创建 `quote_results_submitted` outbox。
- Agent 调 ERP：已实现 outbox、worker、HTTP 投递、失败重试；ERP 侧专用路径通过配置项接入。
- 对话 action skills：Agent 已能用 ERP token 读取 `/getInfo` 并调用 `/api/agent/procurement/actions/*`；ERP 侧已新增当前用户 action controller/service。
- 询价、报价、ERP award、正式接单、跟单异常：已完成 Agent 接口级闭环实测。
- 旧的 ERP 全流程上传执行临时 demo 文档已废弃；当前主线不再由 Agent 编排 ERP 上传、审批、拆单、决策和订单生成。
- 下一步主线：按责任路由方案补 `agent_tasks/agent_task_events`、统一待办 API、任务卡和角色职责矩阵，让待办工作台真正做到不记忆聊天历史、处理完即移除；长期会话继续作为用户主动新建的角色对话保存。
