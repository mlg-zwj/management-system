# scheduling_query

只读查询局域网排产系统数据。仅用于 `production_planner` 排产人员常驻会话。

允许调用的场景：

- 用户询问待排产、已排产、延期、生产中等排产订单列表。
- 用户询问某个工单下有哪些零件。
- 用户询问某个工单或零件的工序、工时、工艺路线。
- 用户询问某台设备、机台、资源的排程。

不要调用的场景：

- 用户要求正式排产、批量排产、重排、退回、取消排产。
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

字段说明：

- `intent`: 只能是 `list_orders`、`order_parts`、`part_operations`、`machine_schedule`。
- `filters.order`: 工单号，例如 `WO202606110001`。
- `filters.part`: 零件号或排产系统返回的零件 `name`。
- `filters.machine`: 设备/机台/资源名称。

所有查询都是只读，不允许生成、修改或确认排产结果。
