# Agent 询价、下单与跟单接口说明

本文档描述本 Agent 系统在“ERP 主控 + Agent 供应商协同”边界下的接口和状态流转。

Agent 主动调用 ERP 的回调接口契约见：[Agent 调 ERP 回调接口对接文档](2026-06-08-agent-to-erp-callback-api.md)。

## 0. 登录与身份边界

正式演示和 ERP 联调时，采购员、供应商等业务角色都从 ERP 登录。CAI_GOU 不要求业务用户再输入本地账号；前端由 ERP 携带登录 token 打开 Agent 页面，例如：

```txt
http://localhost:19081/chat?embedded=erp&token=<ERP token>
```

CAI_GOU 后端通过请求头 `x-procurement-token` / `x-erp-token` / `x-erp-authorization` 读取 ERP token，并调用 ERP `/getInfo` 校验当前用户身份。新增身份检查接口：

```http
GET /api/auth/erp-context
x-procurement-token: Bearer <ERP token>
```

返回字段包括 `scopeType`、`userId`、`userName`、`roleKeys`、`permissions`、`dept`、`site`、`partnerId`、`partnerName`、`displayRole` 和 `availableRoleResidents`。`availableRoleResidents` 只作为 ERP 身份上下文辅助信息；CAI_GOU 不根据管理员身份自动预加载所有角色会话。正式入口由 ERP AI 管理菜单显式传入 `roleResident / roleTitle / roleLabel`，例如采购主管入口打开 `/chat?embedded=erp&roleResident=purchase_manager&roleTitle=采购主管AI对话`。供应商任务按 ERP `partnerId` 匹配 CAI_GOU 本地供应商主数据的 `externalSupplierId`，不再依赖 CAI_GOU 本地 supplier 登录账号。本地 CAI_GOU 账号只保留为开发和兼容入口。

角色常驻会话边界：

- 超级管理员可以通过 ERP AI 管理菜单的显式入口打开指定非供应商角色常驻会话。
- 普通角色只能进入自己的角色常驻会话，不能互看其他角色。
- 供应商角色不使用单一默认会话；供应商有很多实体和订单，继续按供应商身份、任务和订单隔离。
- ERP 超级管理员进入 `/chat` 时，如果未携带 `roleResident`，CAI_GOU 不会自动读取所有角色会话；应从 ERP AI 管理菜单进入具体角色入口。

## 1. ERP 推送采购员拆单任务

采购主管审批通过后，如果当前演示链路默认只有一个采购员，ERP 可以先把待拆单采购任务投射到采购员常驻会话：

```http
POST /api/external/procurement-intake-tasks
Authorization: Bearer <PROCUREMENT_TOKEN>
Content-Type: application/json
```

核心字段：

| 字段 | 必填 | 说明 |
|---|---:|---|
| `requestKey` | 是 | 幂等/业务追踪键，建议使用 ERP 审批后的稳定任务键 |
| `buyerErpUserId` / `buyerAuthUserId` | 否 | 指定采购员；不传时本地 dev 环境会兜底到唯一采购员或 dev 用户 |
| `orderNo` / `requestNo` | 否 | 展示给采购员的单号 |
| `details` | 是 | 待拆单明细 |
| `suppliers` | 否 | 系统候选供应商；用于 ERP 路由和询价任务，不在采购员拆单卡手动选择 |
| `splitGroups` | 否 | ERP 预拆分组；任务卡按固定分组展示，不支持采购员合并或重拆 |
| `quoteTtlHours` | 否 | 询价窗口，默认 24 小时 |

兼容 lzm/ERP 审批流时，`requestKey` 可以不直接放在顶层，但 payload 必须提供可推导的稳定字段。Agent 会按顺序从 `requestKey / taskKey / approvalKey / businessKey / idempotencyKey / requestId / externalRequestId / externalOrderId / orderNo / requestNo` 取第一个非空值作为幂等键。审批结果可放在 `approvalResult`、`purchaseApproval`、`purchaseRequest`、`designImport`、`payload` 等嵌套对象内；`details/items/materials/rows/previewRows/detailList` 会规范化为明细，`suppliers/candidateSuppliers/supplierList` 会规范化为候选供应商，`splitGroups/groups/dispatchGroups` 会规范化为拆单分组。

Agent 收到后会写入采购员常驻会话 `buyer_procurement_tasks`，并持久化 `workflow.buyer.procurement_intake_received` 事件。采购员在任务卡为每个固定拆单分组选择收货地区后调用：

同一 `requestKey` 重复推送时，Agent 更新同一张采购员任务卡并发布 `workflow.buyer.procurement_task_updated`，不会重复追加新的任务消息。已经发布询价的任务会保留原 `status/publishResult/publishedAt`，避免重复发布。

```http
POST /api/procurement/buyer-tasks/{taskId}/publish-inquiry
Authorization: Bearer <buyer/admin token 或 ERP 当前采购员 token>
```

请求体 `groups` 必须保留固定分组，并为每个分组提供 `receiveSiteId / receiveSiteName / receiveSiteType / receiveAddressSnapshot`。采购员不需要提交供应商选择；后端使用任务候选供应商和 ERP 路由结果发布询价。该接口会把每个拆单分组转换为现有询价订单，并自动投射到供应商常驻会话。后续报价、截单、ERP 比价、award、正式接单仍沿用下面的供应商协同状态机。

## 2. ERP 直接推送订单

ERP 审批、拆单完成并确定询价供应商候选范围后，调用：

```http
POST /api/external/procurement-orders
Authorization: Bearer <PROCUREMENT_TOKEN>
Content-Type: application/json
```

核心字段：

| 字段 | 必填 | 说明 |
|---|---:|---|
| `requestKey` | 是 | 幂等键，同一值重复推送会返回已有订单 |
| `orderType` | 是 | `quote` 表示批量询价，`purchase` 表示正式采购单接单 |
| `orderNo` | 否 | ERP 订单号，未传时使用 `requestKey` |
| `externalOrderId` | 否 | ERP 内部订单 ID |
| `requestNo` | 否 | 来源请购单号 |
| `quoteTtlHours` | 否 | 询价窗口，默认 24 小时 |
| `replyTimeoutMinutes` | 否 | 正式接单超时，默认 10 分钟 |
| `details` | 否 | 订单明细 |
| `suppliers` | 是 | ERP 提供的询价候选供应商列表；询价阶段不要求已有报价后排序 |

供应商匹配优先级：

1. `supplierCode`
2. `externalSupplierId` / `supplierId`
3. `authUserId` / `supplierAuthUserId`

本地未找到供应商时，系统会创建占位供应商；后续在设置页绑定 supplier 角色用户后，该供应商登录即可看到待办。

## 3. ERP 比价后选择下单供应商

ERP 完成比价并选出正式下单供应商后，调用：

```http
POST /api/external/procurement-orders/{agentOrderId}/award
Authorization: Bearer <PROCUREMENT_TOKEN>
Content-Type: application/json
```

请求体包含 `suppliers` 或 `selectedSuppliers`，这里的顺序应来自 ERP 比价决策后的正式接单优先级。Agent 会把订单切到 `purchase` 阶段，只发布第一家供应商，其他供应商保持 `queued`。第一家拒单或超时后，后台 worker 自动上报异常并发布下一家。

## 4. 报价收集与提交 ERP 比价

供应商在 Agent 任务卡提交报价后，CAI_GOU 只保存该供应商最新版报价，并把订单保持在 `awaiting_backend_order`。报价窗口内其他供应商仍可继续报价，已报价供应商也可在截止前更新报价。

提交 ERP 比价有两种触发方式：

1. 采购员主动截单：对已有报价的询价单调用提交接口，系统会关闭其他未提交供应商的报价表单，把已收集报价提交 ERP 排序比价。
2. 默认到期提交：`quoteTtlHours` 到期后，如果已有供应商报价，后台维护任务会自动创建 `quote_results_submitted` outbox 并关闭报价表单；如果没有任何报价，订单变为 `quote_expired`。

```http
POST /api/procurement/purchase-orders/{agentOrderId}/submit-quotes
Authorization: Bearer <buyer/admin token>
```

系统会创建 `quote_results_submitted` outbox 事件，后台 worker 投递到 `PROCUREMENT_CALLBACK_QUOTE_PATH`。报价提交后供应商表单关闭，后续等待 ERP 排序比价并通过 `/api/external/procurement-orders/{agentOrderId}/award` 返回正式下单供应商。

采购员在 Agent 内处理报价时使用采购常驻会话：

```http
GET /api/sessions/buyer-resident
Authorization: Bearer <buyer/admin token>
```

供应商提交报价成功后，系统会向对应 `buyerUserId` 的采购常驻会话写入 `workflow.buyer.quote_received` 事件，并在会话 state 的 `buyer_quote_notifications` 中保留兜底快照。对话外层提醒只展示供应商名称、订单号、明细数量、已收报价数量和提交时间；报价金额、行价、交期和备注只在采购员点击“查看详情”后展示。采购员在详情弹窗内点击“截单比价”时，仍调用上面的 `submit-quotes` 接口。

## 5. 回调配置

所有回 ERP 的事件先写入 `external_callback_outbox`，再由后台 worker 投递；路径未配置时事件不会丢失，只会等待配置。

| 配置项 | 说明 |
|---|---|
| `PROCUREMENT_BASE_URL` | ERP 后端 Base URL |
| `PROCUREMENT_TOKEN` | ERP 推送鉴权，也用于 Agent 回调 ERP |
| `PROCUREMENT_CALLBACK_QUOTE_PATH` | 报价提交回调路径 |
| `PROCUREMENT_CALLBACK_EXCEPTION_PATH` | 拒单、超时、无人接单、跟单异常路径 |
| `PROCUREMENT_CALLBACK_ACCEPTANCE_PATH` | 供应商正式接单成功路径 |
| `PROCUREMENT_CALLBACK_FOLLOWUP_PATH` | 跟单提醒路径 |
| `PROCUREMENT_WORKER_INTERVAL_SECONDS` | 后台扫描周期，默认 30 秒 |

## 6. ERP 主流程边界

旧的“由 CAI_GOU 或外部 AI 工作流串起 ERP 上传、审批、拆单、决策、订单生成”的临时 demo 文档已废弃。当前本文档只描述 ERP 与 Agent 的协同边界：ERP 主流程自行完成审批等权威动作；采购主管审批后的固定拆单分组地区确认可以投射到采购员常驻对话内由任务卡承接，CAI_GOU 不替 ERP 做权限审批。

已核验 `D:\lutonglin\Desktop\ERPsystem` 当前分支为 `main`。对接时只需要关注以下协同相关接口类别：

| 类别 | ERP controller | 用途 |
|---|---|---|
| 系统回调 | `procurement_agent_callback_controller.py` | Agent outbox 投递报价结果、接单、拒单、异常和跟单事件 |
| 当前用户 action | `procurement_agent_action_controller.py` | 对话里由 ERP 当前用户 token 发起的采购员/供应商写操作 |
| 当前用户查询 | `procurement_query_controller.py` | 对话任务卡读取当前用户可见的采购订单、明细和协同状态 |
| ERP 主流程原生接口 | 采购、供应商、到货、入库相关 controller | 由 ERP 页面和 ERP 服务内部使用；不是 CAI_GOU 当前测试起点 |

Agent 当前回调事件与 ERP 配置建议：

| Agent outbox 事件 | 建议配置项 | 现状 |
|---|---|---|
| `quote_results_submitted` | `PROCUREMENT_CALLBACK_QUOTE_PATH` | 当前 ERP 已有 `/api/agent/procurement/quote-results` 系统回调入口，可承接 outbox 投递；它不是当前 ERP 用户 token 的人员 action 接口。 |
| `supplier_order_accepted` | `PROCUREMENT_CALLBACK_ACCEPTANCE_PATH` | 当前 ERP 已有 `/api/agent/procurement/order-acceptance` 系统回调入口，可承接正式接单成功回调。 |
| `supplier_rejected` / `supplier_reply_timeout` / `no_supplier_accepted` | `PROCUREMENT_CALLBACK_EXCEPTION_PATH` | 当前 ERP 已有 `/api/agent/procurement/exceptions` 系统回调入口，可承接拒单、超时、无人接单等事件；事件语义仍需 ERP 侧确认状态落点。 |
| `followup_due` | `PROCUREMENT_CALLBACK_FOLLOWUP_PATH` | 当前 ERP 已有 `/api/agent/procurement/followups` 系统回调入口，可承接跟单提醒事件。 |
| `followup_exception` / `supplier_followup_exception` | `PROCUREMENT_CALLBACK_EXCEPTION_PATH` | 可通过 `/api/agent/procurement/exceptions` 投递；字段和 ERP 异常状态落点需继续确认。 |

注意：上述是 Agent outbox 使用系统回调 token 调 ERP 的接口。对话 action skill 使用 ERP 当前用户 token 的写操作接口尚未完全对齐，详见 [ERP 联动采购 Agent 升级静态复核](../../events/2026-06-08/2026-06-08-ERP联动采购Agent升级静态复核.md)。

## 7. 状态流转

- 采购员拆单任务：`pending_split` -> `inquiry_published`。
- 询价：`quote_collecting` -> `awaiting_backend_order` -> `quote_submitted_to_erp`，或无报价到期变为 `quote_expired`。
- 供应商报价表单：`published` 可提交，提交后为 `quoted`，24 小时窗口内可重复提交最新版；采购员主动提交或窗口到期提交 ERP 后变为 `submitted_to_erp`。
- 正式接单：第一家 `published`，其余 `queued`；拒单或超时后自动发布下一家。
- 接单成功：订单变为 `accepted`，未使用的供应商分配变为 `closed`，系统创建跟单任务。
- 全部失败：订单变为 `no_supplier_accepted`，并写入 ERP 异常 outbox。
