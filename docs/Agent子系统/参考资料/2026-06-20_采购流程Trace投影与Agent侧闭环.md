# 采购流程 Trace 投影与 Agent 侧闭环

## 当前目标

采购闭环优先在 Agent 对话里完成验收。ERP 继续作为采购、供应商、仓库和入库的业务权威，但 ERP 页面不再作为本阶段闭环主入口。

设计、采购、供应商、仓库等角色共用一条 `procurement_trace_events` 流程追踪投影，通过 `correlation_id`、`requestNo`、`orderNo`、`partNo`、`moldNo`、`designOrderId` 关联。

当前阶段重点是 Agent 底层设施稳定，不是继续细拆采购/设计内部工作。采购与设计默认作为同一个 `modules/procurement` 维护边界，由同一负责人维护；后续不同 workflow 有专人维护时，再按真实职责拆出更细 owner。

## 角色可见边界

- 设计角色只看流程状态、责任角色、当前阻塞点和下一步动作。
- 设计角色不能直接读取采购内部服务、供应商报价明细和敏感比价字段。
- 采购角色可以看到完整采购处理 payload，用于继续拆单、询价、确认报价和跟单。
- 供应商角色只看与自身订单响应、发货、异常相关的公开字段。
- 仓库角色后续通过同一 trace 查看发货、到货、入库相关状态。

## 状态链

Agent 对外统一返回以下流程链，不要求每条 trace 都经过所有节点：

```text
设计已提交
已生成采购申请
采购待拆单
询价中
报价待确认
已下单
待供应商接单
供应商已接单 / 已拒单
生产或备货中
已发货
到货 / 入库
异常处理中
ERP 待回写
ERP 已回写
ERP 回写失败 / 待重试
```

## 后端实现规则

- 新采购状态必须先写事件或投影 handler，再由 trace API 对外读取。
- 需要跨角色继续处理的真实业务节点，同时写入 `workflow_instances / workflow_steps`，再由统一任务平台投影待办；trace 只负责流程可视化，不承担待办状态机。
- 设计问“模号采购到哪了”“采购申请谁在处理”“哪个零件已下单/询价”等问题，只读 trace 投影。
- 不允许设计角色 API 直接依赖 `procurement_orders.py`、`buyer_procurement_tasks.py` 或供应商内部实现。
- ERP 侧只做小适配，例如补充 `requestKey`、`externalInquiryId`、回调结果和关联键。
- 小蓝点预加载优先基于 trace 的 `unread_roles`，不再等用户点进页面后才临时拉采购内部详情。

## 当前代码入口

- 后端模型：`agent/backend/app/db/models/procurement_trace.py`
- 后端迁移：`agent/backend/app/db/migrations/versions/0009_procurement_trace_events.py`
- Trace 服务：`agent/backend/app/modules/procurement/tracing/service.py`
- 事件投影：`agent/backend/app/modules/procurement/handlers/trace_projection.py`
- ERP 定标/正式下单 trace payload：`agent/backend/app/modules/procurement/adapters/external_order_trace_payloads.py`
- ERP 回写 outbox trace：`agent/backend/app/modules/procurement/handlers/erp_callback_outbox.py`
- ERP 回写 trace payload：`agent/backend/app/modules/procurement/adapters/erp_callback_trace_payloads.py`
- API：`GET /api/procurement/traces`
- 小蓝点轻量汇总 API：`GET /api/procurement/traces/summary`
- 角色已读清除 API：`POST /api/procurement/traces/read`
- 前端 trace API client：`agent/frontend/src/modules/procurement/trace/api.ts`
- 前端卡片：`agent/frontend/src/modules/procurement/trace/ProcurementTraceCard.tsx`
- 前端卡片挂载：`agent/frontend/src/modules/procurement/trace/registerProcurementTraceSessionCard.tsx`
- 前端会话卡片 registry：`agent/frontend/src/platform/sessionCards/`
- 前端小蓝点 provider：`agent/frontend/src/modules/procurement/trace/roleAttention.ts`
- Workflow 平台：`agent/backend/app/platform/workflows/`
- 供应商发货到货 workflow 适配：`agent/backend/app/modules/procurement/handlers/supplier_arrival_workflow.py`

## 后续开发模板

新增一个流程分支时按这个顺序做：

1. 在采购事件或现有投影点里确定 `event_type`、`correlation_id` 和业务标识。
2. 在 `trace_projection.py` 增加状态映射，明确 `status_label`、`responsible_role`、`blocker`、`next_action`。
3. ERP outbox 状态变化走 `erp_callback_trace_payloads.py`，不要在 outbox handler 里拼业务字段。
4. ERP 定标/正式下单这类已有 handler 投影点走 `external_order_trace_payloads.py`，不要在 `procurement_orders.py` 里拼 trace。
5. 只把公开字段写入 trace payload，敏感字段留在采购内部服务。
6. 根据角色设置 `visible_roles` 和 `unread_roles`。
7. 给投影映射和角色过滤补最小单元测试。
8. 前端只通过 `modules/procurement/trace/api.ts` 消费 trace API，不再从大组件或 `lib/api.ts` 里拼采购内部状态。
9. 需要在会话顶部展示时，只新增或调整业务 session card 注册项，不直接修改 `SessionConversation.tsx`。

如果只是为了小蓝点或侧边栏预加载，新增或调整 role attention provider，并优先读 `/api/procurement/traces/summary`，不要拉完整 trace 列表，也不要把采购 trace 逻辑写回 `AppSidebar.tsx`。用户进入流程追踪卡片并成功读取列表后，调用 `/api/procurement/traces/read` 清除当前角色的 `unread_roles`，再触发 role attention 刷新事件。

`/api/procurement/traces/summary?role_key=...` 和 trace 列表的 `unread_count` 按当前 `role_key` 统计未读；即使当前用户是管理员，带了 roleResident 入口时也只返回该角色相关提醒，避免设计、采购、供应商、仓库的小蓝点互相污染。

供应商发货成功后，`SupplierShipmentRecorded` 同时产生两类 Agent 侧结果：

- trace 投影显示采购链路已到 `已发货`，负责多角色流程追踪和未读提醒。
- `supplier_shipment_arrival` workflow 创建仓库 `warehouse_arrival_confirm` 待办，负责后续到货确认协同。

这两个投影都不替代 ERP 的到货、入库和库存权威状态。

## 验收口径

本阶段验收不追 ERP 页面级闭环，只验收 Agent 侧：

- 设计常驻会话能看到“流程追踪”卡片。
- 采购、供应商、仓库能复用同一 trace，但字段按角色过滤。
- 采购事件、供应商事件和 ERP 回写事件可以进入同一 trace。
- ERP 定标/正式下单后，trace 能显示 `已下单`，下一步指向 `待供应商接单或拒单`。
- ERP callback outbox 入队、发送成功、发送失败或延迟重试时，trace 能显示 `ERP 待回写`、`ERP 已回写`、`ERP 回写待重试` 或 `ERP 回写失败`。
- 单个副作用失败不阻断主业务提交。
- 小蓝点可以从 trace 未读事件预加载。
- 用户查看流程追踪后，当前角色的小蓝点可以被清除，其他角色的未读不被误清。
