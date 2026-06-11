# procurement_action

执行真实 ERP 采购协同写操作。该 skill 只负责把结构化动作交给 ERP；ERP token、ERP 角色、ERP 数据权限是最终权限来源。

## When To Call

- 用户明确要求发布询价、派发供应商报价任务。
- 用户明确要求把已收集报价提交给 ERP 比价或采购决策。
- 用户明确要求对 ERP 比价结果发起正式接单确认。
- 供应商明确提交报价、确认接单、拒单或交期回复。
- 供应商明确上报延期、缺料、无法交付等异常。
- 用户明确处理跟单提醒、跟单异常或交付进度状态。

## Do Not Call

- 用户只是查询订单、明细、协同任务或进度；这种情况用 `procurement_query`。
- 用户没有提供足够的业务标识，例如 requestKey、dispatchId、orderId、supplierId、taskId。
- 用户只是表达意图但还需要人工确认，例如“要不要发给这些供应商？”。
- 当前请求没有 ERP token；写操作不能使用 CAI_GOU 本地账号代替 ERP 当前用户。

## Tool

```json
{
  "name": "procurement_action",
  "arguments": {
    "skillName": "dispatch_quote | submit_quote_results | award_supplier_acceptance | supplier_reply | supplier_exception | followup_status",
    "payload": {}
  }
}
```

## Safety Rules

- `payload` 必须保留用户或业务卡片里的真实 ID，不要编造订单号、供应商 ID 或任务 ID。
- 报价和接单是两个阶段：供应商报价只能走 `supplier_reply` 的报价载荷，不能直接当作正式接单。
- 每个写操作都必须让 ERP 服务端再次按当前用户鉴权；Agent 不根据自然语言自行放权。
- 对同一事件重复调用时必须带 `eventId` 或足以生成幂等键的业务字段。

## Required Payload

- `dispatch_quote`：必须带来源标识（如 `requestKey/sourceId/groupId/orderId`）和固定分组地区信息（如 `receiveSiteId/receiveSiteName`）；供应商范围由任务候选供应商或 ERP 路由提供。
- `submit_quote_results`：必须带来源标识和报价结果（如 `quoteResults/quotes/supplierQuotes/detailsWithQuotes`）。
- `award_supplier_acceptance`：必须带来源标识和选中供应商。
- `supplier_reply`：必须带 `dispatchId` 或 `orderSupplierId`，并区分 `replyType`：
  - `quote_submit`：供应商报价，必须带总价或明细报价。
  - `accept_order`：正式接单确认。
  - `reject_order`：正式拒单。
- `supplier_exception`：必须带派发/供应商任务标识和异常原因。
- `followup_status`：必须带任务标识和状态/事件内容。

CAI_GOU 会根据 ERP `/getInfo` 的 `roleKeys` 做本地软校验；不匹配时不调用 ERP。ERP 仍必须做最终鉴权。
