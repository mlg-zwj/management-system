# 采购联调 Debug 测试接口

本文档记录 CAI_GOU 本地开发环境可用的人工造数接口，用于绕过 ERP 上传/拆单前置步骤，直接调试“拆单后 Agent 询价、供应商报价、ERP award、正式接单”链路。

> 这些接口只在 `ENV=dev` 时挂载，路径前缀为 `/api/debug/procurement`。

## 测试文件

| 文件 | 用途 |
|---|---|
| `tests/fixtures/procurement/m250231-p4-hardware-quote-task.json` | M250231-P4 五金询价任务 payload，包含明细和候选供应商 |
| `tests/fixtures/procurement/m250231-p4-hardware-details.csv` | 同一批零件的 CSV 明细，便于人工查看或导入对照 |
| `tests/fixtures/procurement/procurement-debug.http` | 可直接复制执行的 HTTP 请求集合 |

默认供应商：

| 供应商 | ERP partnerId/externalSupplierId | 编码 |
|---|---:|---|
| 米思米（中国）精密机械贸易有限公司 | 920210 | S03.0071 |
| 青岛科达五金机电有限公司 | 920212 | S03.0078 |
| 上海标准件采购测试供应商 | 920213 | S03.0081 |

## 接口清单

### 查看测试场景

```http
GET http://127.0.0.1:19080/api/debug/procurement/scenarios
```

返回当前可用场景、fixture 根目录和说明。

### 查看场景 payload

```http
GET http://127.0.0.1:19080/api/debug/procurement/scenarios/m250231-p4-hardware
```

用于检查将要推入订单服务的明细和供应商列表。

### 人工生成询价任务

```http
POST http://127.0.0.1:19080/api/debug/procurement/quote-task
Content-Type: application/json

{
  "scenario": "m250231-p4-hardware",
  "quoteTtlHours": 24
}
```

预期结果：

- 创建 `businessStage=quote`、`status=quote_collecting` 的采购订单。
- 给候选供应商生成 `published` 询价任务。
- 返回 `order.id`，后续模拟 ERP award 要用这个 ID。

只发给米思米时：

```json
{
  "scenario": "m250231-p4-hardware",
  "supplierExternalIds": [920210]
}
```

### 查看调试订单

```http
GET http://127.0.0.1:19080/api/debug/procurement/purchase-orders?debugOnly=true&limit=20
```

用于确认订单阶段、状态、供应商 assignment、报价/接单 reply 是否落库。

### 查看供应商侧任务

```http
GET http://127.0.0.1:19080/api/debug/procurement/supplier-orders/920210
```

用于验证 ERP 供应商账号对应的 `partnerId=920210` 是否能看到任务。供应商在 ERP 登录后进入采购 AI 会话时，也应该能看到同一批任务卡。

### 查看 Agent 回调 ERP outbox

```http
GET http://127.0.0.1:19080/api/debug/procurement/callbacks?limit=20
```

只看报价提交 ERP 事件：

```http
GET http://127.0.0.1:19080/api/debug/procurement/callbacks?eventType=quote_results_submitted&limit=20
```

采购员主动提交报价或询价窗口到期后，应出现 `eventType=quote_results_submitted`；如果 ERP 回调地址未配置，`status` 可能停在 `failed` 或 `pending`，但能证明 Agent 已创建回调任务。

### 人工提交供应商报价

```http
POST http://127.0.0.1:19080/api/debug/procurement/supplier-orders/{assignmentId}/quote
Content-Type: application/json

{
  "supplierExternalId": 920210,
  "deliveryDate": "2026-06-25",
  "finalConfirmedPrice": 1280,
  "remark": "debug 报价"
}
```

预期结果：

- 供应商 assignment 变成 `quoted`。
- 订单变成 `awaiting_backend_order`，继续等待其他供应商报价。
- 此时不会出现 `quote_results_submitted`；采购员主动提交或询价窗口到期后才会生成比价回调 outbox。

### 模拟 ERP award

```http
POST http://127.0.0.1:19080/api/debug/procurement/purchase-orders/{orderId}/award
Content-Type: application/json

{
  "scenario": "m250231-p4-hardware",
  "supplierExternalId": 920210,
  "replyTimeoutMinutes": 10
}
```

预期结果：

- 原询价订单切到 `businessStage=purchase`。
- 米思米 assignment 变成 `requiresPrice=false`、`inquiryMode=acceptance_only`。
- 供应商侧任务卡从报价变成正式接单确认。

### 人工确认正式接单

```http
POST http://127.0.0.1:19080/api/debug/procurement/supplier-orders/{assignmentId}/accept
Content-Type: application/json

{
  "supplierExternalId": 920210,
  "deliveryDate": "2026-06-28",
  "remark": "debug 接单"
}
```

预期结果：

- 供应商 assignment 变成 `status=accepted`。
- 订单状态变成 `accepted`。
- outbox 出现 `supplier_order_accepted`，用于回调 ERP。

## 推荐调试顺序

1. 启动 CAI_GOU 后端 `19080` 和前端 `19081`。
2. 调 `POST /api/debug/procurement/quote-task` 生成询价任务。
3. 用 ERP 供应商账号登录，进入采购 AI 会话，查看供应商任务卡；或者用 debug `quote` 接口人工提交报价。
4. 采购员主动调用 `POST /api/procurement/purchase-orders/{orderId}/submit-quotes`，或把询价窗口调到到期后跑维护任务。
5. 调 `GET /api/debug/procurement/callbacks?eventType=quote_results_submitted` 看报价提交 outbox。
6. 拿 `quote-task` 返回的 `order.id` 调 award 接口。
7. 回到供应商侧刷新或进入会话，确认任务卡进入正式接单阶段；或者用 debug `accept` 接口人工确认接单。
8. 调 `GET /api/debug/procurement/callbacks?eventType=supplier_order_accepted` 看接单回调 outbox。

## 注意事项

- 这些接口不替代 ERP 主流程验收，只用于 CAI_GOU 接口级和浏览器任务卡调试。
- 不传 `requestKey` 时会自动生成唯一 key；传固定 `requestKey` 时会复用已有订单，便于重复查看幂等行为。
- 供应商匹配优先依赖 `externalSupplierId/partnerId`，因此 ERP 供应商用户的 `partnerId` 必须和 fixture 中的值一致。
