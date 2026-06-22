# 开发者协作入口

日期：2026-06-18

本目录保存 ERPsystem 项目级开发协作规则。目标是让重构后的项目同时满足两件事：

1. 合并重构后仍能完整运行旧代码已有能力。
2. 多个开发人员可以分别推进不同角色、不同任务流程，尽量不互相干涉。

## 当前结论

当前项目已经具备统一任务底座、模块化 TaskCenter、workflow 最小 API、流程追踪 trace、小蓝点预加载、会话顶部卡片 registry、会话时间线 renderer registry、侧边栏会话可见性扩展点 registry、会话交互 registry 和输入路由 registry，但仍处于过渡期。采购/设计当前作为同一个 `modules/procurement` 维护边界，采购主流程保持核心受控区，由 1-2 人维护；其他人围绕统一任务、workflow、trace、role queue、session card 和模块 adapter 并行开发。

## 先读顺序

| 文档 | 用途 |
| --- | --- |
| [2026-06-21_开发人员快速手册.md](2026-06-21_开发人员快速手册.md) | 新人或协作开发开始前的速查入口。 |
| [2026-06-18_最终目标与阶段验收路线.md](2026-06-18_最终目标与阶段验收路线.md) | 判断当前完成度、下一阶段做什么、验收什么。 |
| [2026-06-18_多人并行开发规则.md](2026-06-18_多人并行开发规则.md) | 规定哪些地方能改、哪些地方不能继续堆业务逻辑。 |
| [2026-06-18_大文件迁移与事件化协作计划.md](2026-06-18_大文件迁移与事件化协作计划.md) | 规定大文件迁移、事件 handler 和后端业务模块落地路线。 |
| [2026-06-18_模块分工与Ownership.md](2026-06-18_模块分工与Ownership.md) | 明确平台、采购、供应商、仓库、审批等模块负责人边界。 |
| [2026-06-18_任务与Workflow开发模板.md](2026-06-18_任务与Workflow开发模板.md) | 新增任务卡、workflow 步骤和后端任务生产者时按此执行。 |

## 当前硬规则

1. ERP 主系统仍是业务权威，Agent 只做协同、任务投影、提醒、智能辅助和跨角色流转。
2. 新任务必须进入统一 `agent_tasks`，新流程必须优先挂到 `workflow_instances / workflow_steps`。
3. 新流程状态要能进入 trace 或明确说明不需要追踪；小蓝点预加载优先走 role attention / trace summary，不等用户点进会话后再临时加载。
4. 新前端任务卡只能放到 `agent/frontend/src/modules/{domain}/taskCards/`。
5. 新会话顶部卡片只能通过 `agent/frontend/src/platform/sessionCards/` registry 挂载，业务注册项放在 `agent/frontend/src/modules/{domain}/.../register*SessionCard.tsx`。
6. 新会话时间线业务渲染只能通过 `agent/frontend/src/modules/platform/conversation/timelineRendererRegistry.ts` 挂载，业务渲染器放在 `agent/frontend/src/modules/{domain}/conversationTimelineRenderers.tsx`。
7. 新侧边栏会话可见性例外只能放到 `agent/frontend/src/modules/{domain}/session/sidebarVisibility.ts`，并通过 `agent/frontend/src/modules/sidebarVisibility/registerDefaultSidebarSessionVisibility.ts` 注册。
8. 新会话交互动作只能放到业务模块，并通过 `agent/frontend/src/modules/conversationInteractions/registerDefaultConversationInteractions.ts` 注册。
9. 新输入文本到 workflow 的路由只能放到业务模块，并通过 `agent/frontend/src/modules/conversationInputRoutes/registerDefaultConversationInputRoutes.ts` 注册。
10. `TaskCenter` 只能是平台 shell，不写采购、供应商、仓库、审批业务展示。
11. 业务 task card 可以 type import `AgentTask` 等 API 类型；运行时 task / workflow 动作必须使用 `agent/frontend/src/platform/tasks/actions.ts` 导出的 `transitionTaskFromCard()`、`appendTaskEventFromCard()`、`transitionWorkflowStepFromCard()`、`appendWorkflowEventFromCard()`，不要在业务卡片里直接 import 底层 API 或 `@/platform/roleAttention`。
12. `SessionConversation.tsx` 不再新增业务卡片、业务交互 request import 或大段输入意图判断，只允许兼容旧能力和逐步迁移。
13. `SessionConversation.tsx` 的历史业务直连 import 已冻结，只能删除或迁入 registry，不允许新增未登记业务模块 import。
14. 采购主流程是核心受控区，不做多人并发大重构。
15. 后端新增业务分支只能进入 `modules/{domain}/handlers/` 或 `modules/{domain}/adapters/`。
16. 采购/设计相关 FastAPI dependency getter 放到 `agent/backend/app/modules/procurement/dependencies.py`，不要把采购 workflow 构造逻辑写回全局 `agent/backend/app/dependencies.py`。

## 每次开发前检查

```powershell
cd D:\lutonglin\Desktop\ERPsystem
git status --short --branch
```

如果工作区有他人未提交改动，先确认改动文件是否和本次任务重叠。不要回退或覆盖他人改动。
