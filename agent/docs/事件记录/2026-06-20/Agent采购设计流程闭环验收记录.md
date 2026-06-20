# Agent采购设计流程闭环验收记录

日期：2026-06-20

## 当前目标

本轮只收尾 Agent 侧采购人员全流程和设计人员流程追踪的验收底座。ERP 只作为采购主数据、回调状态和回写结果的权威来源，不追 ERP 页面级闭环。

当前可验收范围：

- 采购主链 trace 覆盖设计提交、采购申请生成、待拆单、询价、报价确认、下单、供应商接单/拒单、备货、发货、到货/入库、异常、ERP 回写及重试状态。
- 设计人员可按模号、采购申请或零件询问采购进度，返回统一流程链、当前责任、阻塞点和下一步动作。
- 设计人员视图不暴露敏感比价、供应商内部处理明细和采购内部决策细节。
- 采购人员可在 Agent 侧看到采购待办、处理拆单/询价动作，并在 session、task、workflow、role queue 中同步状态。
- 小蓝点提醒支持预加载，并支持按 sourceId 局部刷新。

## 接入规则

- 采购和设计暂按同一个 `agent/backend/app/modules/procurement` 维护边界推进。
- 新采购/设计事件先进入 handler 或 adapter，再由 trace projector 投影到统一 trace。
- 旧 service/router 只保留 facade、兼容入口和事务编排，不继续增加业务分支。
- 采购 task 状态变更必须同时更新 resident session 和统一 `agent_tasks` 投影。
- role queue 只读取 active 状态任务；已完成任务应通过统一投影归一为 `done`，不再出现在待办中。
- role attention provider 负责小蓝点预加载；采购 trace 使用 `procurement_trace`，角色待办使用 `role_queue`。
- 面向设计人员的查询统一走 trace 查询视图，只返回状态、责任角色、阻塞点、下一步动作和流程链。
- 涉及 ERP 回写的状态必须保留 `pending/succeeded/retry/failed` 的可追踪结果，失败和重试不得只停留在日志中。

## 验收清单

- 设计人员问“这个模号采购到哪了？”时，Agent 返回该模号相关 trace 的流程链和当前节点。
- 设计人员问“这个采购申请谁在处理？”时，Agent 返回当前责任角色和下一步动作。
- 设计人员问“哪个零件已经下单，哪个还在询价？”时，Agent 按明细或 trace 节点区分下单、询价、报价待确认等状态。
- 设计人员问“供应商有没有接单、发货、异常？”时，Agent 只返回供应商接单/拒单、备货、发货、异常处理状态，不返回敏感比价和内部细节。
- 采购人员收到 ERP 审批后的采购申请后，role queue 和任务卡能看到待拆单任务。
- 采购人员发布询价后，resident session 移除 active 待拆单任务，历史保留，统一 `agent_tasks` 同步为完成状态。
- role queue 不再显示已完成的采购拆单任务。
- 小蓝点在侧边栏预加载时可见，不依赖用户进入会话后才刷新。
- 前端任务卡动作完成后能按 `role_queue` 或 `procurement_trace` 局部刷新提醒。
- 后续新增业务只接入 event、handler、adapter、trace projector、task card、role attention provider，不横向拆非采购模块。

## 本轮之外

- ERP 页面级采购闭环。
- 非采购主链模块重构。
- 供应商待办页和进行中订单页拆分。
- 为降低文件行数而做的纯重构。
