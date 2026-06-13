# ERPsystem 工作说明

默认使用中文、简洁有效的方式工作。结论优先基于当前代码、接口、日志、数据库和运行状态，不只复述 README。

## 修改后的回复要求

做出修改后，回复必须说明：

- 为了什么改动。
- 决定的方法是什么。
- 改动涉及的范围。
- 验证结果。

## 文档保存位置

新增或更新文档前，先判断文档属于哪个层级，避免把 ERP 主系统、ERP + Agent 集成和 Agent 子系统资料混在一起。

### ERPsystem 项目级文档

保存到 `docs/`。

适用内容：

- 整个 `ERPsystem` 的总览、文档导航、待办和交付说明。
- ERP 主系统本身的业务、数据库、页面、后端、前端和部署说明。
- ERP 与 Agent 合并部署、启动脚本、环境变量、数据库迁移和交付包说明。
- 跨 ERP 与 Agent 的集成边界、联调结论和项目级变更记录。

推荐目录：

- `docs/README.md`：项目级文档入口和文档存放规则。
- `docs/deployment/`：部署、启动、停止、环境准备和交付包说明。
- `docs/procurement/`：ERP 采购主流程、ERP 与 Agent 采购集成方案。
- `docs/changes/`：项目级变更记录，文件名推荐 `YYYY-MM-DD_简短英文或拼音主题.md`。
- `docs/待执行.md`：项目级待办和后续工作。

### Agent 子系统文档

保存到 `ruoyi-fastapi-backend/agent/docs/`。

适用内容：

- Agent 后端、前端、会话、任务卡、事件重放、outbox、角色能力和 skills。
- Agent 调 ERP、ERP 调 Agent 的接口契约。
- Agent 内部实现、联调经验、测试记录和事件日志。
- 只影响 Agent 子系统的架构、API、数据库和业务规则。

推荐目录：

- `ruoyi-fastapi-backend/agent/docs/README.md`：Agent 文档入口。
- `ruoyi-fastapi-backend/agent/docs/reference/`：长期有效的架构、角色、API、数据库和业务参考。
- `ruoyi-fastapi-backend/agent/docs/events/YYYY-MM-DD/`：某次分析、决策、实施、联调或验证记录。
- `ruoyi-fastapi-backend/agent/docs/archive/`：废弃但需要保留上下文的历史资料。

### 判断规则

- 如果文档描述“整个项目怎么部署、怎么交付、ERP 和 Agent 如何一起运行”，放根 `docs/`。
- 如果文档描述“Agent 自己怎么工作、接口怎么设计、会话和任务卡怎么实现”，放 `ruoyi-fastapi-backend/agent/docs/`。
- 如果同时涉及 ERP 和 Agent，但重点是集成边界、部署或项目交付，放根 `docs/`，并链接到 Agent 细节文档。
- 如果同时涉及 ERP 和 Agent，但重点是 Agent 的接口实现、事件流或角色能力，放 Agent 文档，并在根 `docs/README.md` 或相关集成文档中保留链接。

## 修改边界

- 不要整理、回退或覆盖用户未提交的无关改动。
- 不要把旧 ERP AI 模块或历史 demo 整包搬进当前主线。
- 需要长期规则时优先更新对应 `README.md` 或 `reference` 文档；一次性过程记录放 `changes` 或 `events`。
