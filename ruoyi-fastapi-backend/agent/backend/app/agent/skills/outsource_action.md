# outsource_action（完整版生产可用）

执行委外项目决策、批量询价加工方、定标选标、原料发料、成品收货确认等写操作。

## Safety Level

本工具属于**高风险写操作（WRITE ACTION）**。

调用后会直接影响业务数据（项目状态 / 询价 / 定标 / 出入库 / 收货），必须严格满足触发条件。

## When To Call

仅在用户同时满足以下条件时调用：

### 1. 必须包含明确项目标识

以下任一即可：
- 项目号（如：E26-0001）
- 工单号
- 已绑定的委外批次号

### 2. 必须包含明确"写操作意图"

必须出现明确动作词，例如：
- 决策 / 批准 / 确认项目
- 发询价 / 邀请报价 / 询价加工商
- 定标 / 选标 / 中标 / 确认供应商
- 发料 / 原料发货 / 出库
- 收货 / 到货确认 / 入库确认

### 3. 典型触发示例

- "对 E26-0001 做决策并发询价"
- "帮我给这个项目定标"
- "把 E26-0001 发料出去"
- "确认这个工单收货完成"

### 强制约束

- 必须有项目编号 + 动作意图
- 信息不完整不得调用
- 模糊表达（如"处理一下这个项目"）禁止调用

## Do Not Call

以下情况禁止调用：

- 仅查询项目 / 工单 / 报价 / 进度（使用 outsource_query）
- 仅讨论流程或概念
- 没有项目编号
- 用户表达模糊（如"帮我看看这个怎么样"）
- 非委外业务场景
- 用户未明确执行动作

## Tool

```json
{
  "name": "outsource_action",
  "arguments": {
    "skillName": "submit_decision | batch_inquiry | award_order | material_ship | product_receipt",
    "payload": {
      "projectNo": "E26-0001"
    }
  }
}
```

## Supported Actions

- `submit_decision`：对草稿/待决策项目执行决策，后台拆图并匹配加工商。
- `batch_inquiry`：向匹配到的加工方发送询价；`payload.supplierIds` 为空时自动选择前 5 家可询价加工方。
- `award_order`：对已有报价定标，生成委外工单；可带 `supplierName` 或 `quotationId`。
- `material_ship`：为项目/工单录入原料发货；可选 `trackingNo`、`logisticsCompany`。
- `product_receipt`：确认最新成品发货单的到货/收货。

## Payload Rules

- `payload.projectNo` 必填，例如 `E26-0001`。
- `batch_inquiry` 可选 `supplierIds`、`deadline`、`title`、`maxSuppliers`。
- 写操作默认 `confirm=true`。
