# scheduling_query

查询局域网排产系统数据，并支持低风险预排产方案生成。仅用于 `production_planner` 排产人员常驻会话。

允许调用的场景：

- 用户询问待排产、已排产、延期、生产中等排产订单列表。
- 用户询问某个工单下有哪些零件。
- 用户询问某个工单或零件的工序、工时、工艺路线。
- 用户要求给某个工单或零件生成预排产方案。
- 用户说“这个工单进行排产”“开始排产”“安排排产”时，按生成预排产方案处理，后续仍需人工确认才可正式写入。
- 用户要求查看刚才或指定会话的预排产结果。
- 用户询问某台设备、机台、资源的排程。
- 用户询问排产运营风险、延期工单、设备负载排名或今天优先处理项。
- 用户询问设备当前状态、当前任务、空闲/故障/停机情况。
- 用户查询生产异常列表或某设备/工单异常。
- 用户要求评估紧急插单影响。
- 用户查询项目或模具维度的排产进度和卡点。
- 用户要求给指定工单生成预排产方案。
- 用户要求默认全部工单生成预排产方案。
- 用户要求查看指定预排产会话的结果。
- 用户要求查看预排产方案里的委外建议。
- 用户要求查询某道工序的委外候选供应商。
- 用户要求预览工艺调整或路线调整影响。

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

```json
{
  "name": "scheduling_query",
  "arguments": {
    "query": "WO202606120004 这个工单进行排产",
    "intent": "preplan_preview",
    "filters": {
      "order": "WO202606120004"
    }
  }
}
```

```json
{
  "name": "scheduling_query",
  "arguments": {
    "query": "查看刚才预排产方案里的委外建议",
    "intent": "outsource_suggestions",
    "filters": {
      "preplanSessionId": "PP-20260611-001"
    }
  }
}
```

```json
{
  "name": "scheduling_query",
  "arguments": {
    "query": "查看热处理委外候选供应商",
    "intent": "outsource_suppliers",
    "filters": {
      "order": "WO202606110001",
      "part": "M250238-P4-UB-07",
      "operation": "热处理"
    }
  }
}
```

```json
{
  "name": "scheduling_query",
  "arguments": {
    "query": "预览 WO202606110001 的热处理工艺调整到 HT-02",
    "intent": "route_adjustment_preview",
    "filters": {
      "order": "WO202606110001",
      "part": "M250238-P4-UB-07",
      "operation": "热处理",
      "targetResource": "HT-02"
    }
  }
}
```

```json
{
  "name": "scheduling_query",
  "arguments": {
    "query": "今天排产风险有哪些？",
    "intent": "risk_summary",
    "filters": {}
  }
}
```

```json
{
  "name": "scheduling_query",
  "arguments": {
    "query": "CNC04 现在在加工什么？",
    "intent": "machine_status",
    "filters": {
      "machine": "CNC04"
    }
  }
}
```

```json
{
  "name": "scheduling_query",
  "arguments": {
    "query": "CNC04 今天有什么异常？",
    "intent": "exception_list",
    "filters": {
      "machine": "CNC04"
    }
  }
}
```

```json
{
  "name": "scheduling_query",
  "arguments": {
    "query": "评估 WO202606120001 插单影响",
    "intent": "urgent_impact",
    "filters": {
      "order": "WO202606120001"
    }
  }
}
```

```json
{
  "name": "scheduling_query",
  "arguments": {
    "query": "M250238-P4 这套模具进度怎么样？",
    "intent": "project_progress",
    "filters": {
      "mold": "M250238-P4"
    }
  }
}
```

字段说明：

- `intent`: 只能是 `list_orders`、`order_parts`、`part_operations`、`machine_schedule`、`machine_status`、`risk_summary`、`exception_list`、`urgent_impact`、`project_progress`、`preplan_preview`、`preplan_result`、`outsource_suggestions`、`outsource_suppliers`、`route_adjustment_preview`。
- `filters.order`: 工单号，例如 `WO202606110001`。
- `filters.part`: 零件号或排产系统返回的零件 `name`。
- `filters.preplanSessionId`: 预排产会话 ID，用于读取指定预排产结果。
- `filters.machine`: 设备/机台/资源名称。
- `filters.operation`: 工序名称，用于查询委外候选供应商。
- `filters.targetResource`: 工艺调整目标设备/资源。

`preplan_preview` 会在排产系统生成预排产会话，属于低风险预排产动作；不允许正式排产、委外下达、重排、退回、取消、工艺调整应用或甘特落库。
`risk_summary`、`machine_status`、`exception_list`、`urgent_impact`、`project_progress` 都是只读查询或影响分析，不直接写入。
`urgent_impact` 返回影响分析后，执行紧急插单必须通过高风险确认卡 `scheduling.urgent.schedule.confirm`。
`outsource_suggestions` 和 `outsource_suppliers` 只展示建议和候选，不执行委外写入。
`route_adjustment_preview` 只做影响预览；应用调整必须通过后端高风险确认卡 `scheduling.route_adjustment.apply`。
