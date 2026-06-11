# Agent 调 ERP 回调接口对接文档

本文档定义 Agent 系统会调用的 ERP 侧接口契约。当前 Agent 已实现 outbox 记录、后台 worker 投递和失败重试；ERP 侧如果暂未提供专用路径，可先按本文档新增接口，再把路径配置到 Agent 环境变量。

## 1. 通用约定

Agent 投递方式：

```http
POST {PROCUREMENT_BASE_URL}/{callback_path}
Authorization: Bearer <PROCUREMENT_TOKEN>
Content-Type: application/json
```

配置项：

| Agent 配置项 | ERP 需提供的能力 | 建议路径 |
|---|---|---|
| `PROCUREMENT_CALLBACK_QUOTE_PATH` | 接收询价报价结果 | `/api/agent/procurement/quote-results` |
| `PROCUREMENT_CALLBACK_ACCEPTANCE_PATH` | 接收供应商正式接单成功 | `/api/agent/procurement/order-acceptance` |
| `PROCUREMENT_CALLBACK_EXCEPTION_PATH` | 接收拒单、超时、无人接单、跟单异常 | `/api/agent/procurement/exceptions` |
| `PROCUREMENT_CALLBACK_FOLLOWUP_PATH` | 接收跟单提醒 | `/api/agent/procurement/followups` |

ERP 响应要求：

| 状态 | Agent 行为 |
|---|---|
| `2xx` | 视为投递成功，outbox 标记 `sent` |
| 非 `2xx` 或网络失败 | 记录 `last_error`，按指数退避重试 |
| 重复事件 | ERP 应按幂等成功处理，返回 `200` 或 `202` |

幂等建议：

- 报价提交：`eventType + requestKey + orderId`
- 接单成功：`eventType + orderSupplierId`
- 拒单/超时/无人接单：`eventType + purchaseOrderId + orderSupplierId`
- 跟单提醒/异常：`eventType + taskId`

## 2. 报价结果回调

对应配置：`PROCUREMENT_CALLBACK_QUOTE_PATH`

Agent 触发时机：采购员主动截单提交已有报价，或询价窗口到期且已有供应商报价时，CAI_GOU 汇总已收集报价并创建 `quote_results_submitted` outbox。供应商提交报价本身只保存报价，不会立即截断其他供应商报价。

```http
POST /api/agent/procurement/quote-results
```

请求体：

```json
{
  "eventType": "quote_results_submitted",
  "requestKey": "REQ-20260604-001",
  "externalOrderId": "ERP-ORDER-1001",
  "orderId": "7d9c9e86-1b5a-4f11-8e2a-47c33ab4f101",
  "orderNo": "PO-20260604-001",
  "requestNo": "PR-20260604-001",
  "quoteResults": [
    {
      "orderSupplierId": "7fb2fb43-2f3e-4884-9e0c-b76c1fd73d12",
      "supplierCode": "S001",
      "supplierName": "供应商 A",
      "finalConfirmedPrice": 1200,
      "linePrices": [
        {
          "detailIndex": 1,
          "quotedPrice": 1200
        }
      ],
      "deliveryDate": "2026-06-10",
      "deliveryDays": null,
      "remark": "含税含运费",
      "quotedAt": "2026-06-04T10:00:00+00:00"
    }
  ],
  "detailsWithQuotes": [
    {
      "name": "五金件 A",
      "quantity": 10,
      "supplierQuotes": [
        {
          "supplierCode": "S001",
          "supplierName": "供应商 A",
          "quotedPrice": 1200
        }
      ]
    }
  ],
  "submittedAt": "2026-06-04T10:05:00+00:00"
}
```

ERP 处理建议：

- 保存 Agent 返回的供应商最新版报价。
- 将请购/拆单组切到 ERP 比价或供应商决策环节。
- 后续 ERP 选中供应商后，回调 Agent 的 `/api/external/procurement-orders/{agentOrderId}/award`。

## 3. 接单成功回调

对应配置：`PROCUREMENT_CALLBACK_ACCEPTANCE_PATH`

Agent 触发时机：正式采购单发布给供应商后，供应商在 Agent 内确认接单。

```http
POST /api/agent/procurement/order-acceptance
```

请求体：

```json
{
  "eventType": "supplier_order_accepted",
  "requestKey": "REQ-20260604-001",
  "externalOrderId": "ERP-ORDER-1001",
  "purchaseOrderId": "7d9c9e86-1b5a-4f11-8e2a-47c33ab4f101",
  "orderSupplierId": "7fb2fb43-2f3e-4884-9e0c-b76c1fd73d12",
  "orderNo": "PO-20260604-001",
  "supplierCode": "S001",
  "supplierName": "供应商 A",
  "reply": {
    "accepted": true,
    "deliveryDate": "2026-06-10",
    "deliveryDays": null,
    "remark": "确认接单"
  },
  "acceptedAt": "2026-06-04T10:10:00+00:00"
}
```

ERP 处理建议：

- 将 ERP 采购订单标记为供应商已接单。
- 保存确认交期。
- 进入送货、到货、入库等后续 ERP 主流程。

## 4. 异常回调

对应配置：`PROCUREMENT_CALLBACK_EXCEPTION_PATH`

可承载事件：

| `eventType` | 触发时机 |
|---|---|
| `supplier_rejected` | 当前供应商正式采购单拒单 |
| `supplier_reply_timeout` | 当前供应商正式采购单超时未回复 |
| `no_supplier_accepted` | 有序供应商全部轮询完仍无人接单 |
| `followup_exception` | 跟单任务到期且交付日期已逾期 |
| `supplier_followup_exception` | 供应商主动上报交付异常 |

```http
POST /api/agent/procurement/exceptions
```

### 4.1 拒单/超时

```json
{
  "eventType": "supplier_reply_timeout",
  "requestKey": "REQ-20260604-001",
  "externalOrderId": "ERP-ORDER-1001",
  "purchaseOrderId": "7d9c9e86-1b5a-4f11-8e2a-47c33ab4f101",
  "orderSupplierId": "7fb2fb43-2f3e-4884-9e0c-b76c1fd73d12",
  "orderNo": "PO-20260604-001",
  "supplierCode": "S001",
  "supplierName": "供应商 A",
  "nextSupplier": {
    "orderSupplierId": "1a98ef25-7c87-4cd2-84bf-8456d94dfef2",
    "supplierCode": "S002",
    "supplierName": "供应商 B",
    "supplierPriorityIndex": 2,
    "status": "queued"
  },
  "timeoutMinutes": 10,
  "message": "供应商超过 10 分钟未回复，等待后端判断继续等待还是切到下一家。",
  "createdAt": "2026-06-04T10:20:00+00:00"
}
```

说明：

- `eventType=supplier_rejected` 时字段结构相同，`timeoutMinutes` 可为空。
- `nextSupplier` 不为空表示 Agent 已自动发布下一家供应商。
- ERP 可记录异常并继续等待 Agent 后续接单成功或全部失败事件。

### 4.2 全部供应商失败

```json
{
  "eventType": "no_supplier_accepted",
  "requestKey": "REQ-20260604-001",
  "externalOrderId": "ERP-ORDER-1001",
  "purchaseOrderId": "7d9c9e86-1b5a-4f11-8e2a-47c33ab4f101",
  "orderNo": "PO-20260604-001",
  "lastSupplier": {
    "orderSupplierId": "1a98ef25-7c87-4cd2-84bf-8456d94dfef2",
    "supplierCode": "S002",
    "supplierName": "供应商 B",
    "supplierPriorityIndex": 2,
    "status": "rejected"
  },
  "createdAt": "2026-06-04T10:30:00+00:00"
}
```

ERP 处理建议：

- 将采购订单进入异常处理或人工干预。
- 重新选择供应商后，可再次推送 Agent 或调用 Agent award 接口。

### 4.3 跟单异常

Agent 后台跟单逾期：

```json
{
  "eventType": "followup_exception",
  "taskId": "826f5b2a-08ab-4b38-9c51-dde822d3e7ed",
  "purchaseOrderId": "7d9c9e86-1b5a-4f11-8e2a-47c33ab4f101",
  "orderSupplierId": "7fb2fb43-2f3e-4884-9e0c-b76c1fd73d12",
  "externalOrderId": "ERP-ORDER-1001",
  "deliveryDate": "2026-06-03",
  "dueAt": "2026-06-04T10:00:00+00:00",
  "payload": {
    "orderNo": "PO-20260604-001",
    "requestKey": "REQ-20260604-001",
    "supplierCode": "S001",
    "supplierName": "供应商 A"
  }
}
```

供应商主动上报异常：

```json
{
  "eventType": "supplier_followup_exception",
  "orderSupplierId": "7fb2fb43-2f3e-4884-9e0c-b76c1fd73d12",
  "purchaseOrderId": "7d9c9e86-1b5a-4f11-8e2a-47c33ab4f101",
  "externalOrderId": "ERP-ORDER-1001",
  "orderNo": "PO-20260604-001",
  "supplierCode": "S001",
  "supplierName": "供应商 A",
  "exception": {
    "exceptionType": "delay",
    "partName": "五金件 A",
    "reason": "原材料到货延迟",
    "requestedDeliveryDate": "2026-06-12",
    "extraDays": 2
  },
  "createdAt": "2026-06-04T11:00:00+00:00"
}
```

## 5. 跟单提醒回调

对应配置：`PROCUREMENT_CALLBACK_FOLLOWUP_PATH`

Agent 触发时机：已接单未完成订单到达跟单轮询时间，且尚未逾期。

```http
POST /api/agent/procurement/followups
```

请求体：

```json
{
  "eventType": "followup_due",
  "taskId": "826f5b2a-08ab-4b38-9c51-dde822d3e7ed",
  "purchaseOrderId": "7d9c9e86-1b5a-4f11-8e2a-47c33ab4f101",
  "orderSupplierId": "7fb2fb43-2f3e-4884-9e0c-b76c1fd73d12",
  "externalOrderId": "ERP-ORDER-1001",
  "deliveryDate": "2026-06-10",
  "dueAt": "2026-06-04T10:00:00+00:00",
  "payload": {
    "orderNo": "PO-20260604-001",
    "requestKey": "REQ-20260604-001",
    "supplierCode": "S001",
    "supplierName": "供应商 A",
    "acceptedReply": {
      "accepted": true,
      "deliveryDate": "2026-06-10"
    }
  }
}
```

ERP 处理建议：

- 记录 Agent 已触发跟单提醒。
- 如 ERP 侧已有供应商进度或采购员待办，可转化为 ERP 待办。
- 如 ERP 已完成到货/入库，可在后续专用接口中通知 Agent 关闭跟单任务；当前 Agent 侧尚未定义 ERP 回写关闭接口。

## 6. Agent outbox 重试规则

Agent 后台 worker 会扫描 `external_callback_outbox`：

- `status=pending` 且 `next_attempt_at <= now` 才会投递。
- 未配置 `PROCUREMENT_BASE_URL` 或 callback path 时，不投递，15 分钟后再检查。
- 网络失败或非 `2xx` 响应会记录 `last_error`。
- 未达到 `PROCUREMENT_CALLBACK_MAX_ATTEMPTS` 时继续重试。
- 达到最大次数后标记 `failed`，不再自动投递。
