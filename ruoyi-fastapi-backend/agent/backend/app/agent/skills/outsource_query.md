# outsource_query

只读查询当前 ERP 登录用户可见的委外项目、委外工单、委外批次和加工商匹配结果。

## When To Call

- 当前 activeRole 是 `outsource_manager`，用户想查看委外工单、委外批次、委外项目或委外状态。
- 用户询问某个模号、项目号、委外单号对应的委外进度。
- 用户询问待决策、待发单、待询价的委外事项。
- 用户询问某个委外项目有哪些候选加工商或匹配加工商。

## Do Not Call

- 用户只是普通聊天或解释概念，没有查询 ERP 委外业务数据。
- 用户要求加工方接单、报价、上报进度；这属于 `processor` 视角。
- 用户要求直接修改委外状态、发送询价或确认决策；写操作必须走 ERP 确认接口。

## Tool

```json
{
  "name": "outsource_query",
  "arguments": {
    "query": "string",
    "intent": "list_orders | order_detail | list_batches | batch_detail | list_pending_projects | list_match_suppliers | list_mold_outsource",
    "filters": {
      "orderNo": "string",
      "batchNo": "string",
      "projectNo": "string",
      "moldNo": "string",
      "keyword": "string",
      "statusText": "string",
      "outsourceScope": "string"
    }
  }
}
```

## Query Argument Rules

- 优先输出结构化 `intent` 和 `filters`；`query` 是兼容字段。
- 泛查委外工单用 `intent=list_orders`、`filters={}`、`query=""`。
- 查委外批次用 `intent=list_batches`；查批次明细用 `batch_detail`。
- 查待处理项目或待发单事项用 `list_pending_projects`。
- 查加工商匹配结果用 `list_match_suppliers`，尽量带 `projectNo`。
- 用户提供模号时优先放到 `filters.moldNo`；提供项目号时放到 `filters.projectNo`。
