# scheduling_query

查询局域网排产系统数据，并支持低风险预排产方案生成。仅用于 `production_planner` 排产人员常驻会话。

允许调用的场景：

- 用户询问待排产、已排产、延期、生产中等排产订单列表。
- 用户询问某个工单下有哪些零件。
- 用户询问某个工单或零件的工序、工时、工艺路线。
- 用户询问某台设备、机台、资源的排程。
- 用户要求给指定工单生成预排产方案。
- 用户要求默认全部工单生成预排产方案。
- 用户要求查看指定预排产会话的结果。

不要调用的场景：

- 用户要求正式排产、正式批量排产、重排、退回、取消排产。
- 用户要求委外下达、工艺调整应用、甘特移动落库。
- 用户询问采购、仓库、供应商、设计审批等非排产问题。

工具调用示例：

```json
{
  "name": "scheduling_query",
  "arguments": {
    "query": "查看当前待排产工单",
    "intent": "list_orders",
    "filters": {}
  }
}
```

```json
{
  "name": "scheduling_query",
  "arguments": {
    "query": "查看 WO202606110001 的零件清单",
    "intent": "order_parts",
    "filters": {
      "order": "WO202606110001"
    }
  }
}
```

```json
{
  "name": "scheduling_query",
  "arguments": {
    "query": "查看 WO202606110001 的工序",
    "intent": "part_operations",
    "filters": {
      "order": "WO202606110001",
      "part": "M250238-P4-UB-07"
    }
  }
}
```

```json
{
  "name": "scheduling_query",
  "arguments": {
    "query": "查看今天机台排程",
    "intent": "machine_schedule",
    "filters": {}
  }
}
```

```json
{
  "name": "scheduling_query",
  "arguments": {
    "query": "给 WO202606110001 做预排产",
    "intent": "preplan_preview",
    "filters": {
      "order": "WO202606110001"
    }
  }
}
```

```json
{
  "name": "scheduling_query",
  "arguments": {
    "query": "查看预排产会话 PP-20260611-001 的结果",
    "intent": "preplan_result",
    "filters": {
      "preplanSessionId": "PP-20260611-001"
    }
  }
}
```

字段说明：

- `intent`: 只能是 `list_orders`、`order_parts`、`part_operations`、`machine_schedule`、`preplan_preview`、`preplan_result`。
- `filters.order`: 工单号，例如 `WO202606110001`。
- `filters.part`: 零件号或排产系统返回的零件 `name`。
- `filters.machine`: 设备/机台/资源名称。
- `filters.preplanSessionId`: 预排产会话号。

`preplan_preview` 会在排产系统生成预排产会话，属于低风险预排产动作；不允许正式排产、委外下达、重排、退回、取消、工艺调整应用或甘特落库。
