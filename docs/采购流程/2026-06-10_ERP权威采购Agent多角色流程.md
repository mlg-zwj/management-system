# ERP 权威采购 Agent 多角色流转任务文档

## 目标

把从设计上传到采购跟单、供应商发货、仓库收货的多角色流程整理为可实现任务。原则是：

- ERP 是业务事实权威侧。
- Agent 只承接协同过程、提醒、询问、消息和状态解释。
- AI 侧状态不得替代 ERP 主流程状态；产生业务事实时必须调用 ERP 原服务落库。
- 设计删除、驳回、采购取消等 ERP 动作必须同步关闭 AI 侧未完成任务。

## 当前设计订单删除边界

当前后端删除入口：

- `DELETE /design/order/{request_id}`
- 服务：`DesignOrderService.delete_design_order_services`

当前不能删除的边界是：**已经下单**。

代码判断方式是查询设计订单明细是否已经被采购订单明细引用：

```text
PurchaseOrderDetail.request_detail_id in 当前设计订单明细 id
并且关联 PurchaseOrder 未删除
```

因此当前规则为：

| 阶段 | 是否可删除 | 说明 |
| --- | --- | --- |
| 设计上传已导入 | 可以 | 删除后 `purchase_request.is_deleted = 1`。 |
| 设计主管未确认 | 可以 | 删除后关闭关联 AI dispatch。 |
| 已转采购审批但未下单 | 可以 | pending 审批会取消。 |
| 采购审批通过但未下单 | 可以 | 拆单组会软删。 |
| 已拆单、已询价、已比价但未生成采购订单明细 | 可以 | AI dispatch 需要同步关闭。 |
| 已生成采购订单/采购订单明细 | 不可以 | 返回“已下单的设计订单不能删除”。 |
| 已发货、到货、入库 | 不可以 | 已经包含采购订单明细，因此天然被拦截。 |

删除/驳回后的同步结果：

- `purchase_request.status = 4`
- 删除：`purchase_request.approval_status = cancelled`
- 驳回：`purchase_request.approval_status = rejected`
- `purchase_request.current_stage_code = cancelled`
- 删除：`purchase_request.is_deleted = 1`
- pending 的 `wf_process_instance` 标记 `cancelled`
- 对应待办取消
- 未下单拆单组软删
- 关联 `purchase_supplier_ai_dispatch.status = closed`
- 追加 `purchase_supplier_ai_message.event_type = status_change`

## 角色

| 角色 | 主要动作 | ERP 权威侧 |
| --- | --- | --- |
| 设计人员 | 上传设计清单，确认导入 | `purchase_request`、`purchase_request_detail` |
| 设计主管 | 删除、驳回、转采购审批 | `purchase_request`、`wf_*` |
| 采购审批人 | 审批采购申请 | `wf_process_instance`、`wf_todo_task`、`purchase_request` |
| 采购员 | 拆单、确认供应商、下单 | `purchase_request_split_group`、`purchase_request_supplier_decision`、`purchase_order` |
| Agent | 询价、排序建议、跟单提醒、异常询问 | `purchase_supplier_ai_dispatch`、`purchase_supplier_ai_message` |
| 供应商 | 报价、接单/拒单、反馈异常、提交发货 | ERP 原服务更新候选报价、订单接单、发货单 |
| 仓库人员 | 收到发货推送、实际到货后点击收货 | `purchase_supplier_delivery`、`purchase_supplier_arrival_confirm`、`material_inbound` |

## 权威表边界

| 业务事实 | 权威表 | Agent 表 |
| --- | --- | --- |
| 设计上传生成采购申请 | `purchase_request`、`purchase_request_detail` | 无 |
| 人工审批 | `wf_process_instance`、`wf_todo_task`、`wf_approval_record`、`purchase_request.approval_status` | 无 |
| 拆单 | `purchase_request_split_group`、`purchase_request_split_group_detail` | 可读，不替代 |
| 询价派发 | `purchase_supplier_ai_dispatch` | 权威承载协同任务 |
| 供应商报价过程 | `purchase_supplier_ai_dispatch.reply`、`purchase_supplier_ai_message` | 权威承载协同过程 |
| 报价确认/比价结果 | `purchase_request_group_supplier_candidate`、`purchase_request_supplier_decision` | 只保留证据和消息 |
| 定标/下单 | `purchase_order`、`purchase_order_detail` | `dispatch.status = accept_pending` |
| 接单/拒单 | `purchase_order.supplier_confirm_status` | `dispatch.status = accepted/rejected` |
| 发货 | `purchase_supplier_delivery`、`purchase_supplier_delivery_detail` | 记录询问/回复 |
| 仓库到货确认 | `purchase_supplier_arrival_confirm`、`purchase_supplier_arrival_confirm_detail` | 只读提醒 |
| 入库 | `material_inbound`、`material_inbound_detail` | 只读闭环 |

## 主流程

### 1. 设计上传

入口：

- `/design/upload/parse`
- `/design/upload/confirm-import`

落库：

- 创建 `purchase_request`
- 创建 `purchase_request_detail`
- `source_system = design_upload`
- `approval_status = design_pending`
- `current_stage_code = approval_confirm`

Agent 动作：

- 不介入。
- 不写 AI 派发表。

### 2. 设计主管确认或删除

确认入口：

- `/design/order/{request_id}/approve`

落库：

- 创建 `wf_process_instance`
- 创建 `wf_todo_task`
- `purchase_request.approval_status = pending`
- `purchase_request.workflow_instance_id = instance.id`

删除入口：

- `/design/order/{request_id}`

删除要求：

- 只要没有 `purchase_order_detail` 引用当前设计明细，就允许删除。
- 删除时关闭关联 AI dispatch。

### 3. 采购审批

入口：

- `/workflow/approve`
- 或采购审批页面封装接口

审批通过：

- `wf_process_instance.status = approved`
- `purchase_request.status = 1`
- `purchase_request.approval_status = approved`
- `current_stage_code` 推进到下一阶段

审批驳回：

- `wf_process_instance.status = rejected`
- `purchase_request.approval_status = rejected`
- 需要同步关闭关联 AI dispatch。

### 4. 拆单

入口：

- `/purchase/workbench/split/confirm`

落库：

- `purchase_request_split_group`
- `purchase_request_split_group_detail`

Agent 动作：

- 只读拆单组和候选供应商。
- 不把拆单结果只存在 AI 表。

### 5. Agent 自动排序询价

触发条件：

- 拆单组生成后。
- 候选供应商池可用。
- 拆单组尚未定标、尚未下单。

拆单组路由判定：

- 已新增 ERP 权威路由预览：`PurchaseDecisionService.preview_group_route_services`。
- 这个函数只做实时判定，不新增独立状态列。
- Agent、采购页面、定时任务都先调用同一个函数，再决定下一步动作。
- `dispatch_quote` 已改为先调用 ERP 路由预览，不再在 Agent 内部保留独立价格判断。

ERP 权威读取：

- `purchase_request_split_group`
- `purchase_request_split_group_detail`
- `purchase_request_group_supplier_candidate`
- ERP 价格主数据和价格计算服务
- `supplier_split_category_config`
- `supplier_receive_site_priority`
- `partner`
- `purchase_order`、`purchase_order_detail`

判定输出：

| 字段 | 取值 | 含义 |
| --- | --- | --- |
| `priceStatus` | `priced` | 至少一个候选供应商已有完整明细价格和汇总价。 |
| `priceStatus` | `partial_priced` | 部分供应商或部分明细有价格，需要补价或人工确认。 |
| `priceStatus` | `unpriced` | 当前候选供应商没有可用价格，需要询价。 |
| `priceStatus` | `blocked` | 当前拆单组不可继续询价或下单。 |
| `routeStatus` | `direct_award` | 可按价格排序，自动询问采购是否定标下单。 |
| `routeStatus` | `inquiry_required` | 需要创建询价 dispatch。 |
| `routeStatus` | `manual_review` | 价格不完整或规则冲突，需要采购员处理。 |
| `routeStatus` | `blocked` | 拆单组已定标、已下单、已删除或候选供应商不可用。 |

推荐接口：

- `GET /purchase/decision/{groupId}/route-preview`
- 入参：候选 `supplierIds`
- 出参：`priceStatus`、`routeStatus`、`candidateSuppliers`、`blockedReason`、`decisionPayload`

路由规则：

- `priceStatus = priced` 且未下单时，返回 `direct_award`。
- `priceStatus = unpriced` 时，返回 `inquiry_required`。
- `priceStatus = partial_priced` 时，优先返回 `manual_review`，由采购确认补价、询价或直接选供应商。
- 拆单组已定标或已生成订单时，返回 `blocked`。

Agent 落库：

- `routeStatus = inquiry_required/manual_review` 时，为每个供应商创建或更新 `purchase_supplier_ai_dispatch`
- `source_type = split_group`
- `source_id = split_group.id`
- `stage = quote`
- `status = quote_pending`
- `priority_index = 排序结果`
- `payload = 派发快照`
- 追加 `purchase_supplier_ai_message`
- `routeStatus = direct_award` 时，不创建询价 dispatch，直接转入比价定标确认。
- `routeStatus = blocked` 时，不创建询价 dispatch，也不生成订单。

### 6. 供应商报价/异常回复

供应商报价：

- Agent 接收供应商报价。
- `dispatch.status = quote_replied`
- `dispatch.reply = 报价内容`
- 写 `purchase_supplier_ai_message`

报价提交 ERP：

- 采购确认或规则确认后，更新：
  - `purchase_request_group_supplier_candidate.status = quoted`
  - `purchase_request_group_supplier_candidate.price`
  - `purchase_request_supplier_decision`

供应商异常：

- Agent 记录异常消息。
- 需要业务处理时，映射到 ERP 异常或采购转单流程。

### 7. 比价定标与下单

触发条件：

- 报价齐全或超时达到决策条件。
- Agent 给出排序建议。
- 采购员确认，或系统规则自动确认。

ERP 权威动作：

- 调用采购决策服务确认供应商。
- 调用订单生成服务创建 `purchase_order`、`purchase_order_detail`。
- 更新 `purchase_request_split_group.group_status`。

Agent 同步：

- 对中标供应商创建/更新 `dispatch`
- `source_type = purchase_order`
- `source_id = purchase_order.id`
- `stage = accept`
- `status = accept_pending`
- 非中标供应商关闭：
  - `status = closed`
  - `closed_reason = 未中标/比价结束`

### 8. 供应商接单/拒单

供应商接单：

- 必须调用 ERP 接单服务。
- 更新 `purchase_order.supplier_confirm_status = 已接单`
- 更新接单时间、接单人、备注。
- `dispatch.status = accepted`
- `dispatch.closed_at = now`

供应商拒单：

- 必须调用 ERP 拒单服务。
- 更新 `purchase_order.supplier_confirm_status = 已拒单`
- `dispatch.status = rejected`
- 触发采购转单或重新询价。

### 9. 跟单询问有无异常

触发条件：

- 采购订单已接单。
- 尚未发货或尚未完全发货。
- 到预计交期前按规则触发，例如 T-1、T-0。

ERP 权威读取：

- `purchase_order`
- `purchase_order_detail.latest_expected_date`
- `purchase_supplier_delivery`
- `purchase_supplier_delivery_detail`

Agent 动作：

- 向供应商询问“是否存在延期、缺料、物流或质量异常”。
- 写 `purchase_supplier_ai_message`
- 可以更新 `dispatch.stage = followup`
- 可保留 `dispatch.status = accepted`，或扩展为 `followup_pending/followup_replied`。

供应商反馈无异常：

- 写消息即可。
- 不改 ERP 主状态。

供应商反馈异常：

- 写消息。
- 创建或更新 ERP 异常记录：
  - 优先映射 `purchase_supplier_delivery_exception`
  - 或进入采购转单/延期处理流程
- ERP 异常状态为权威。

### 10. 到期询问是否已发货

触发条件：

- 到达 `purchase_order_detail.latest_expected_date` 或订单预计到货/发货日期。
- ERP 中未存在足量 `purchase_supplier_delivery_detail`。

Agent 动作：

- 向供应商询问“是否已发货，若已发货请填写物流/发货数量/预计到达时间”。
- 写 `purchase_supplier_ai_message`。

供应商回复未发货：

- 写消息。
- 根据原因创建异常或延期任务。

供应商回复已发货：

- 必须调用 ERP 发货服务创建或更新：
  - `purchase_supplier_delivery`
  - `purchase_supplier_delivery_detail`
- `purchase_supplier_delivery.status = shipping`
- `arrival_status = pending_arrival_confirm`
- 记录物流单号、承运商、发货数量、预计到达时间。
- 已接入 Agent action：`supplier_reply.replyType = ship_order`，会复用 ERP 供应商发货服务创建发货单。

### 11. 仓库收到发货推送

触发条件：

- ERP 中生成 `purchase_supplier_delivery`
- 状态为 `shipping` 或待到货确认。

ERP 推送：

- 消息中心推送给仓库角色。
- 待办入口指向到货确认页面。
- 可同时通知采购员。
- 仓库常驻聊天页展示 ERP 消息中心里的供应商发货提醒，并提供到货确认、入库登记入口。

仓库看到：

- 发货单号
- 供应商
- 采购订单
- 物料/数量
- 物流单号
- 预计到达时间
- 收货点

Agent 动作：

- 可读 ERP 发货状态并解释。
- 不把仓库收货状态写在 AI 表。

### 12. 实际物流到货后仓库点击收货

入口：

- `/purchase/arrival-confirm/{deliveryId}/confirm`

落库：

- `purchase_supplier_arrival_confirm`
- `purchase_supplier_arrival_confirm_detail`
- 更新 `purchase_supplier_delivery.arrival_status`
- 更新到货数量。

后续：

- 如果需要入库，进入物料入库流程。
- 入库权威表为 `material_inbound`、`material_inbound_detail`。

Agent 动作：

- 读取到货/入库结果，用于后续闭环提示。
- 不直接替代仓库确认。

## Agent 定时任务建议

第一版复用 `sys_job`，不新建独立 Agent task 表。

| 任务 | 扫描 ERP 条件 | Agent 行为 | ERP 写入 |
| --- | --- | --- | --- |
| 询价超时扫描 | `dispatch.stage = quote` 且 `deadline_at < now` | 标记超时、通知采购 | 可推进比价或重新询价 |
| 接单超时扫描 | `dispatch.stage = accept` 且供应商未接单 | 询问/提醒供应商 | 必要时采购转单 |
| 交期前异常询问 | 已接单，未发货，交期 T-1/T-0 | 问有无异常 | 有异常才写 ERP 异常 |
| 到期发货询问 | 到期未发货或发货不足 | 问是否已发货 | 已发货则创建发货单 |
| 到货提醒 | 已发货，预计到达日 | 推送仓库 | 仓库点击收货才写到货 |

## 同步规则

1. ERP 删除/取消主单时，关闭 AI dispatch。
2. ERP 生成订单后，设计订单不能删除。
3. AI 询问、对话、重试只写 AI 消息。
4. 供应商报价确认后，必须写 ERP 候选/决策表。
5. 定标下单必须写 ERP 订单表。
6. 接单/拒单必须写 ERP 订单接单状态。
7. 发货必须写 ERP 发货单。
8. 仓库收货必须由仓库在 ERP 点击确认。
9. AI 列表默认隐藏 `closed/cancelled`，详情可追溯。
10. 清测试数据时可物理删除 AI message/dispatch；业务操作只关闭不物理删。

## 实施清单

### 后端

- 已完成：设计订单删除/驳回时关闭关联 `purchase_supplier_ai_dispatch`。
- 已完成：AI 派发列表默认隐藏 `closed/cancelled`。
- 已完成：新增拆单组 ERP 权威路由预览函数，统一返回有价、无价、部分价格和阻断状态。
- 已完成：`dispatch_quote` 改为调用路由预览函数，不在 Agent 动作内部保留独立判断。
- 待做：采购申请审批驳回/取消时复用同一关闭服务。
- 待做：拆单组删除、重新拆单时关闭旧 split_group dispatch。
- 已完成：定标后关闭未中标供应商 dispatch，保留 `closed_reason = 未中标/比价结束`。
- 已完成：供应商已发货回复后调用 ERP 发货单创建服务。
- 已完成：发货单创建后推送仓库消息中心，并路由到到货确认页。
- 已完成：供应商异常反馈在能关联发货单/明细时写入 `purchase_supplier_delivery_exception`。
- 已完成：新增 `sys_job` 可调用的交期前异常询问和到期发货询问任务入口。
- 已完成：聊天内闭环保持只调用 ERP 开放 action/job，任务权威状态仍来自 ERP 表。

### 前端

- 设计订单页：删除按钮保持“已下单不可删”的提示。
- AI 供应商协同页：默认不展示 `closed/cancelled`，详情保留关闭原因。
- 采购页：展示 Agent 询价排序建议，但确认动作仍走 ERP。
- 供应商页：提供报价、接单/拒单、异常反馈、发货填写入口。
- 仓库页：发货推送进入到货确认页面；仓库常驻聊天页可看到供应商发货提醒并进入到货确认/入库登记。

### 测试

- 已覆盖：拆单组已有完整价格时，Agent 按路由预览 `direct_award` 自动转供应商接单确认。
- 已覆盖：拆单组无价格时，路由预览返回 `inquiry_required`。
- 已覆盖：拆单组部分价格时，路由预览返回 `manual_review`。
- 已覆盖：拆单组已定标或已下单时，Agent 按路由预览 `blocked` 阻断重复询价/下单。
- 已覆盖：定标后关闭未中标供应商 dispatch。
- 已覆盖：供应商异常反馈可映射到 ERP 发货异常表。
- 已覆盖：交期前/到期发货询问扫描会生成 followup dispatch。
- 设计删除后 AI dispatch 关闭。
- 采购审批驳回后 AI dispatch 关闭。
- 重新拆单后旧 split_group dispatch 不再出现在默认列表。
- 定标后未中标 dispatch 关闭。
- 已覆盖：供应商发货回复后生成 ERP 发货单，并返回 `deliveryId/deliveryNo`。
- 已覆盖：仓库常驻聊天页展示供应商发货提醒，并保留到货确认/入库登记入口。
- 仓库点击收货后生成到货确认记录。
- 清测试数据脚本覆盖 `purchase_supplier_ai_message`、`purchase_supplier_ai_dispatch`。

## 验收标准

- ERP 设计订单删除后，设计列表看不到该单，AI 默认任务列表也看不到关联任务。
- 已下单设计订单无法删除。
- Agent 询价、跟单、催发货全过程可追溯，但业务状态以 ERP 页面为准。
- 供应商说“已发货”后，仓库能收到 ERP 发货推送。
- 仓库实际到货后点击收货，ERP 到货/入库链路继续推进。
- 任一角色刷新页面后看到的状态来自 ERP 权威表或由 ERP 权威表聚合得出。
