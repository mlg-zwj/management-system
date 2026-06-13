# reference 文档

本目录保存长期有效的接口、数据库和业务参考资料。文件也保留日期前缀，表示最初沉淀或最近确认的时间。

## 项目架构

| 文档 | 说明 |
|---|---|
| [AI_AGENT_GUIDE.md](AI_AGENT_GUIDE.md) | AI 新会话文档向导、经验区入口和按任务选文档的方法 |
| [DOCKER_DEPLOYMENT.md](DOCKER_DEPLOYMENT.md) | Agent 后端、前端、PostgreSQL、认证 PostgreSQL 和 Redis 的 Docker Compose 部署说明 |
| [PROJECT_FLOW_ARCHITECTURE.md](PROJECT_FLOW_ARCHITECTURE.md) | 当前项目定位、流程架构、角色会话、采购状态机、事件重放和新功能开发规范 |
| [ROLE_CAPABILITY_MATRIX.md](ROLE_CAPABILITY_MATRIX.md) | 各 ERP/Agent 角色当前开放、试运行、预留和暂停能力，以及错误展示 AI 润色边界 |

## API

| 文档 | 说明 |
|---|---|
| [2026-06-08-agent-procurement-integration-api.md](api/2026-06-08-agent-procurement-integration-api.md) | ERP 调 Agent 的入站接口、业务状态和 ERP 主流程边界 |
| [2026-06-08-agent-procurement-query-skill-api.md](api/2026-06-08-agent-procurement-query-skill-api.md) | 对话触发当前用户采购订单、明细和供应商协同查询的 skill 对接说明 |
| [2026-06-08-erp-procurement-action-skills-api.md](api/2026-06-08-erp-procurement-action-skills-api.md) | Agent 调 ERP 的采购写操作 action skills、身份上下文和幂等约定 |
| [2026-06-08-agent-to-erp-callback-api.md](api/2026-06-08-agent-to-erp-callback-api.md) | Agent 调 ERP 的回调接口契约、事件 payload 和重试规则 |
| [2026-06-08-procurement-debug-test-interfaces.md](api/2026-06-08-procurement-debug-test-interfaces.md) | 本地 dev-only 采购联调测试接口、fixture 和人工调试顺序 |

## 预留目录

| 目录 | 说明 |
|---|---|
| `database/` | 保留给稳定数据库参考；历史迁移说明已按事件归档到 `events/2026-06-04` |
| `procurement/` | 保留给稳定采购业务参考；当前业务方案已按事件归档到 `events/2026-06-04` |
