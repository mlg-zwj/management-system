# ERP 联动采购 Agent action skills

本文说明 CAI_GOU 在“ERP 主流程 + Agent 对话协同”下新增的采购 action skill 边界。

> 当前状态：CAI_GOU action skill 已统一调用 `/api/agent/procurement/actions/*`。
> ERP 侧已新增同名前缀的当前用户 action controller/service，和原 `/api/agent/procurement/*`
> 系统回调 token 接口分离。因 ERP 主数据库未启动，目前只完成静态/单元验证，仍需真实 token
> 与采购主表联调。

## 1. 身份和权限

- CAI_GOU 前端继续接收 ERP iframe `postMessage` 或 URL 中的 ERP token。
- CAI_GOU 后端调用 ERP 时只透传 ERP token，不把 CAI_GOU 本地用户当作 ERP 用户。
- action skill 执行前会读取 ERP `/getInfo`，规整为：
  - `userId`
  - `userName`
  - `roleKeys`
  - `partnerId`
  - `dept`
  - `site`
  - `permissions`
- `/getInfo` 只作为对话事件和模板上下文；最终权限仍由 ERP 写接口按 token 再次鉴权。
- CAI_GOU 会用 `roleKeys` 做本地软校验：角色不匹配时直接停止调用 ERP，避免自然语言误触发跨角色动作。

## 2. 已声明的 action skills

| skill | ERP path | 角色意图 | 必填业务字段 | 幂等字段 |
|---|---|---|---|---|
| `dispatch_quote` | `/api/agent/procurement/actions/dispatch-quote` | 采购员/采购主管发布询价协同 | 来源标识 + 供应商范围 | `requestKey/sourceType/sourceId` |
| `submit_quote_results` | `/api/agent/procurement/actions/quote-results` | 采购员提交报价给 ERP 比价 | 来源标识 + 报价结果 | `eventId/requestKey/orderId/groupId` |
| `award_supplier_acceptance` | `/api/agent/procurement/actions/award` | ERP 比价后发起正式接单 | 来源标识 + 选中供应商 | `requestKey/orderId/groupId/supplierId` |
| `supplier_reply` | `/api/agent/procurement/actions/supplier-reply` | 供应商报价、接单、拒单 | `dispatchId/orderSupplierId` + `replyType/reply` | `eventId/dispatchId/orderSupplierId` |
| `supplier_exception` | `/api/agent/procurement/actions/exceptions` | 供应商上报异常 | 任务标识 + 异常原因 | `eventId/dispatchId/orderSupplierId/taskId` |
| `followup_status` | `/api/agent/procurement/actions/followups` | 跟单提醒/异常/状态 | 任务标识 + 状态/事件内容 | `eventId/taskId/dispatchId/orderSupplierId` |

接口兼容性和阻塞项详见：[ERP 联动采购 Agent 升级静态复核](../../events/2026-06-08/2026-06-08-ERP联动采购Agent升级静态复核.md)。

## 3. 调用约定

CAI_GOU 调用 ERP：

```http
POST {PROCUREMENT_BASE_URL}{erpPath}
Authorization: Bearer <ERP Admin-Token>
Idempotency-Key: <generated key>
Content-Type: application/json
```

`/api/agent/procurement/actions/*` 使用 ERP 当前登录用户 token；`/api/agent/procurement/*`
仍保留给 ERP 后台或 CAI_GOU outbox 的系统回调 token。

请求体会追加：

```json
{
  "skillName": "supplier_reply",
  "idempotencyKey": "supplier_reply|11",
  "erpContext": {
    "scopeType": "supplier",
    "roleKeys": ["supplier"],
    "partnerId": 920207
  }
}
```

ERP 必须按当前 token 重新判断用户、角色、供应商绑定、部门/站点权限；不要信任 `erpContext` 放权。

## 4. ERP 当前用户 action 实现

ERP 侧新增代码位置：

- `D:\lutonglin\Desktop\ERPsystem\ruoyi-fastapi-backend\module_admin\controller\procurement_agent_action_controller.py`
- `D:\lutonglin\Desktop\ERPsystem\ruoyi-fastapi-backend\module_admin\service\procurement_agent_action_service.py`
- `D:\lutonglin\Desktop\ERPsystem\ruoyi-fastapi-backend\tests\test_procurement_agent_action_static.py`

实现原则：

- controller 使用 `PreAuthDependency + CurrentUserDependency`，只接受 ERP 当前登录 token。
- 不使用 `PROCUREMENT_AGENT_CALLBACK_TOKEN` 或 `x-admin-token`。
- `dispatch_quote` 创建/更新 `purchase_supplier_ai_dispatch` 的询价派发。
- `submit_quote_results` 复用 ERP 回调服务的报价落库/分组待比价逻辑，但入口鉴权来自当前采购用户。
- `award_supplier_acceptance` 复用 ERP `PurchaseDecisionService` 确认采购决策/生成订单，并创建正式接单派发。
- `supplier_reply` 区分 `quote_submit / accept_order / reject_order`；正式接单/拒单复用供应商门户服务，按 `partner_id` 再次校验。
- `supplier_exception`、`followup_status` 复用回调事件落库；供应商身份必须关联 `dispatchId/orderSupplierId/orderId`。
- 幂等依据 `Idempotency-Key`、`idempotencyKey`、`eventId` 或业务字段生成，并记录到 `purchase_supplier_ai_message.external_message_id`。

## 5. 失败策略

- 缺少 ERP token：CAI_GOU 直接拒绝写操作。
- `/getInfo` 失败：CAI_GOU 停止写操作，避免角色上下文不明。
- 缺少业务字段：CAI_GOU 返回 `invalid_payload`，不调用 ERP。
- ERP `roleKeys` 与 skill 角色不匹配：CAI_GOU 返回 `role_mismatch`，不调用 ERP。
- ERP 返回 `401/403`：CAI_GOU 显示 ERP 已拒绝，不写本地权威状态。
- ERP path 未实现：CAI_GOU 返回 `erp_endpoint_missing`；当前代码层已补 `/actions/*`，真实联调时仍可能因部署未更新出现此状态。
- 网络或非 2xx 失败：返回错误并保留对话事件，后续可从业务卡片重试。

## 6. 两阶段边界

报价和接单必须分开：

1. `dispatch_quote` / `supplier_reply` 收集供应商报价。
2. `submit_quote_results` 把报价提交给 ERP 比价。
3. ERP 决策后再用 `award_supplier_acceptance` / `supplier_reply` 完成正式接单确认。

Agent 不允许把“供应商报价”直接解释为“供应商正式接单”。
