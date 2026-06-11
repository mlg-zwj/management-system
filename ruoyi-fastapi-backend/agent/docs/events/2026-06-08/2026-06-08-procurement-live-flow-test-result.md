# 采购 Agent 询价、下单、跟单闭环实测记录

日期：2026-06-08

## 结论

本次已用 CAI_GOU 真实 FastAPI 路由、业务 service、数据库和 outbox 机制跑通一条完整链路：

ERP 推送询价任务 -> 供应商查看询价 -> 供应商报价 -> 采购员提交报价结果给 ERP -> ERP award 选商 -> 供应商查看正式接单任务 -> 供应商正式接单 -> 生成跟单任务 -> 供应商提交跟单异常 -> outbox 回调 ERP。

本次不是浏览器 UI 截图测试，而是接口级实测。由于本地 `19080` 后端进程当时未驻留，测试使用 `httpx.ASGITransport(app=app)` 直接调用项目内 FastAPI 应用；这仍然经过真实 router、依赖鉴权、service、数据库和 outbox 逻辑。

## 实测对象

| 项 | 值 |
|---|---|
| 订单号 | `AIQ80291282` |
| requestKey | `LIVE-CLOSE-80291282` |
| CAI_GOU 订单 ID | `0ea2071b-0994-4cc2-bf8f-0a234a322086` |
| 供应商任务 ID | `a28cbffa-cdfd-40f6-8385-a6dccda8a88e` |
| 供应商编码 | `LT-SUP-80291282` |
| 采购员角色 | `buyer` |
| 供应商角色 | `supplier` |

## 实际交互结果

| 步骤 | 调用 | 实际结果 |
|---|---|---|
| 注册并设置角色 | `POST /api/auth/register`、`PATCH /api/auth/users/{id}` | 采购员从 `user` 变为 `buyer`，供应商从 `user` 变为 `supplier` |
| 采购员维护供应商 | `POST /api/procurement/suppliers` | 供应商主数据创建成功，状态 `active`，绑定供应商登录用户 |
| ERP 推送询价 | `POST /api/external/procurement-orders` | 返回 `created=true`；订单 `businessStage=quote`、`status=quote_collecting`；供应商任务 `status=published`、`requiresPrice=true` |
| 供应商查看询价 | `GET /api/procurement/supplier-orders` | 供应商可见 1 条任务，阶段 `quote`，需要报价 |
| 供应商报价 | `POST /api/procurement/supplier-orders/{id}/reply` | 任务变为 `quoted`；订单变为 `awaiting_backend_order`；报价 `finalConfirmedPrice=1280.5`，明细报价已保存 |
| 采购员提交报价给 ERP | `POST /api/procurement/purchase-orders/{id}/submit-quotes` | 订单变为 `quote_submitted_to_erp`；报价任务变为 `submitted_to_erp`；生成 `quote_results_submitted` outbox |
| ERP award 选商 | `POST /api/external/procurement-orders/{id}/award` | 订单切到 `businessStage=purchase`、`status=awaiting_supplier_acceptance`；供应商任务重新发布，`requiresPrice=false`、`reply=null`、`repliedAt=null` |
| 供应商查看正式接单任务 | `GET /api/procurement/supplier-orders` | 供应商可见 1 条正式接单任务，阶段 `purchase`，不再需要报价 |
| 供应商正式接单 | `POST /api/procurement/supplier-orders/{id}/reply` | 任务变为 `accepted`；订单变为 `accepted`；正式接单回复写入，预计交期 5 天 |
| 跟单任务生成 | 接单 service 内部逻辑 | 生成 `procurement_followup_tasks`，状态 `pending`，交期 `2026-06-13` |
| 供应商提交异常 | `POST /api/procurement/supplier-orders/{id}/exceptions` | 异常记录状态 `submitted`；供应商任务最终变为 `exception_reported` |
| outbox 投递 | `run_maintenance_tick()` | `callbacksSent=3`、`callbacksFailed=0`、`callbacksDeferred=0` |

## 数据库证据

最终订单状态：

```json
{
  "id": "0ea2071b-0994-4cc2-bf8f-0a234a322086",
  "orderNo": "AIQ80291282",
  "requestKey": "LIVE-CLOSE-80291282",
  "businessStage": "purchase",
  "status": "accepted"
}
```

最终供应商任务状态：

```json
{
  "id": "a28cbffa-cdfd-40f6-8385-a6dccda8a88e",
  "supplierCode": "LT-SUP-80291282",
  "businessStage": "purchase",
  "requiresPrice": false,
  "status": "exception_reported",
  "reply": {
    "accepted": true,
    "deliveryDays": 5,
    "remark": "accepted, delivery on schedule"
  }
}
```

outbox 回调结果：

| eventType | callbackPath | status |
|---|---|---|
| `quote_results_submitted` | `/api/agent/procurement/quote-results` | `sent` |
| `supplier_order_accepted` | `/api/agent/procurement/order-acceptance` | `sent` |
| `supplier_followup_exception` | `/api/agent/procurement/exceptions` | `sent` |

跟单任务：

```json
{
  "status": "pending",
  "deliveryDate": "2026-06-13",
  "dueAt": "2026-06-09T00:58:11.943712+00:00"
}
```

异常记录：

```json
{
  "exceptionType": "delay",
  "partName": "LivePartB",
  "reason": "plating schedule delayed, coordination required",
  "extraDays": "1",
  "status": "submitted"
}
```

## 角色边界实测

| 反向操作 | 实际返回 |
|---|---|
| 采购员调用 `GET /api/procurement/supplier-orders` | `403`，`当前角色不能查看供应商订单。` |
| 供应商调用 `POST /api/procurement/purchase-orders/{id}/submit-quotes` | `403`，`当前角色不能提交报价给 ERP。` |

## 本次发现并修正的问题

实测时发现 ERP award 后复用同一个供应商任务进入正式接单阶段，但原报价阶段的 `reply/repliedAt` 会残留，容易让供应商界面误以为已正式接单。

已修正：

- 在 `award_external_procurement_order` 中进入正式接单阶段时清空 `assignment.reply`。
- 同时清空 `assignment.replied_at`、`submitted_at`、`closed_reason`。
- 新增单元测试覆盖“报价提交 ERP 后 award 进入正式接单，必须清空旧报价回复”。

## 回归测试

已执行：

```powershell
.\.venv\Scripts\python.exe -m pytest tests\test_procurement_orders_service.py tests\test_procurement_query_skill.py tests\test_procurement_action_skills.py -q
```

结果：

```text
51 passed
```

## 仍需补充

- 本次是接口和数据库链路实测，不包含前端浏览器任务卡截图。
- 还需要在 `http://localhost:19081` 上做一次采购员和供应商真实页面操作验收，确认任务卡展示、按钮文案和刷新重放体验。
- ERP 侧 outbox 已返回 `sent`，说明回调 HTTP 投递成功；ERP 内部业务表是否完全按预期变更，还需要结合 ERP 日志或 ERP 查询接口复核。
