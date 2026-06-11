# warehouse_query

只读查询仓库人员常驻会话可见的 ERP 库存数据。工具只用于仓库库存查询，不做新增、修改或删除。

## When To Call

- 用户问“物料库/半成品库/成品库/车间临时库有哪些模具号”。
- 用户问“某仓库 + 某模具号 + 有哪些零件/明细/有什么”。
- 用户问“闲置库有什么”或“闲置库有哪些零件”，不需要模具号。

## Do Not Call

- 用户只是问“都有哪些仓库”；这种情况直接回答固定列表：物料库、半成品库、成品库、闲置库、车间临时库。
- 非闲置库查询零件但没有给出模具号时，先提示用户补充模具号，或先查询该仓库模具号。
- 用户要求仓库入库、出库、删除、修改库存等写操作。

## Tools

```json
{
  "name": "warehouse_mold_query",
  "arguments": {
    "warehouseName": "物料库"
  }
}
```

```json
{
  "name": "warehouse_part_query",
  "arguments": {
    "warehouseName": "半成品库",
    "moldNo": "M250238-P4"
  }
}
```

闲置库查询零件时 `moldNo` 传空字符串。
