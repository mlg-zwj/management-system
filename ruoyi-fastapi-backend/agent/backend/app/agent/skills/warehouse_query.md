# warehouse_query

只读查询 ERP 仓库库存。查库只使用这一个 skill：`warehouse_query`，不再使用旧的仓库 tool 名。

## 何时调用

- 用户问“有哪些仓库”“当前有哪些库”：调用 `warehouse_query`，`intent=list_warehouses`。
- 用户问某个仓库有哪些模具号：调用 `warehouse_query`，`intent=list_molds`，填写 `warehouseName`。
- 用户问某仓库某模具号有哪些零件、明细或库存：调用 `warehouse_query`，`intent=list_parts`，填写 `warehouseName` 和 `moldNo`。
- 用户只给模具号并问在哪个仓库、哪些仓库有或要查库：调用 `warehouse_query`，`intent=find_mold_warehouses`，填写 `moldNo`。

## 路由规则

- 只使用 `warehouse_query` 一个工具名，查询差异全部放到 `intent`。
- 闲置库查询零件明细时 `moldNo` 可以为空。
- 用户问闲置库有什么、有哪些或查闲置库时，调用 `warehouse_query`，`intent=list_parts`；闲置库不查模具号列表。
- 非闲置库查询零件明细时必须有 `moldNo`；缺少时先提示用户补充。
- 如果上一轮是某仓库的模具号列表，用户下一轮只输入表格里的模具号，应继承上一轮仓库，按 `intent=list_parts` 查询该仓库该模具号零件明细。
- 如果上一轮跨仓库命中多个仓库，用户需要选择仓库名或序号后再查明细，不要自动猜仓库。
- 用户要查零件流转或加工状态时，不用这个 skill，应使用 `part_status_query`。
- 用户要入库、出库、盘点、删除或修改库存时，不调用查库 skill。

## 工具示例

```json
{
  "name": "warehouse_query",
  "arguments": {
    "intent": "list_parts",
    "warehouseName": "物料库",
    "moldNo": "M250238-P4",
    "question": "查物料库 M250238-P4 的零件库存"
  }
}
```
