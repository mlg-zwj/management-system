# procurement_query

只读查询当前 ERP 登录用户可见的采购订单、订单明细、供应商协同任务、送货状态和供应商物料发货状态。

## When To Call

- 用户想查看当前用户关联的采购订单、采购单、订单列表或最近订单。
- 用户想查看某个采购订单的明细、物料、零件、规格、数量或发货状态。
- 用户想查看供应商询价、报价、接单、协同任务或待交付订单。
- 用户问“还有多少没干完”“待交付多少”“某个订单物料是否发货”等跟单问题。

## Do Not Call

- 用户想上传采购文件、新建采购单、发起下单流程、提交报价或修改业务状态。
- 用户只是普通聊天、解释概念、问系统如何使用，且没有查询当前 ERP 业务数据。
- 用户要求查看内部排产、仓库入库细节或采购金额时，如果当前用户是供应商，不应暴露这些内部信息。

## Tool

```json
{
  "name": "procurement_query",
  "arguments": {
    "query": "string",
    "intent": "list_orders | order_detail | list_dispatches | dispatch_detail",
    "filters": {
      "orderNo": "string",
      "sourceNo": "string",
      "keyword": "string",
      "statusText": "string"
    }
  }
}
```

## Query Argument Rules

- 优先输出结构化 `intent` 和 `filters`；`query` 是兼容字段。
- `query` 只放具体查询条件，例如订单号、供应商名称、项目号、模号。
- 如果用户只是泛查询，例如“查看采购订单”“查一下我的订单”“我当前关联的订单”“看最近采购单”，使用 `intent=list_orders`、`filters={}`，并且 `query` 必须传空字符串。
- 不要把“查看采购订单”“查询订单明细”“我的采购单”这类泛意图原样当作关键词。
- 如果用户给出订单号，例如 `PO20260606002`，`query` 只传该订单号。
- 如果用户给出供应商名称，例如“青岛科宝”，`query` 只传供应商名称。
