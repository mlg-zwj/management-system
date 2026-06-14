# outsource_action（完整版生产可用）

执行委外项目决策、批量询价加工方、定标下单、原料发料、成品收货确认等写操作。

## Safety Level

本工具属于**高风险写操作（WRITE ACTION）**。

调用后会直接影响业务数据（项目状态 / 询价 / 定标 / 出入库 / 收货），必须严格满足触发条件。

## When To Call

仅在用户同时满足以下条件时调用：

### 1. 必须包含明确项目标识

以下任一即可：
- 项目号（如：E26-0001）— **这是最常用、最推荐的标识**
- 工单号（EO-xxx，仅在已经定标生成工单后才存在）

**重要**：用户输入"下单/定标/选标"时，**只需要项目号 + 加工商名称**，**不需要工单号**。
项目号足以定位询价单和报价；后端会按项目号找到对应询价单，再按加工商名称匹配报价。

### 2. 必须包含明确"写操作意图"

必须出现明确动作词，例如：
- 决策 / 批准 / 确认项目
- 发询价 / 邀请报价 / 询价加工商
- **下单** / 定标 / 选标 / 中标 / 确认订单 / 授标 / 选定加工商
- 发料 / 原料发货 / 出库
- 收货 / 到货确认 / 入库确认

### 3. 典型触发示例

- "对 E26-0001 做决策并发询价"
- "给 E26-0001 定标 青岛铂锐迪精密机械有限公司"
- "给 E26-0006 下单 青岛铂锐迪精密机械有限公司"
- "E26-0001 授标给华东精工"
- "把 E26-0001 发料出去"
- "确认 EO-12345 收货完成"

### 强制约束

- 必须有项目编号 + 动作意图
- award_order（下单/定标）需要加工商名称（公司全称或简称均可）
- 信息不完整不得调用
- 模糊表达（如"处理一下这个项目"）禁止调用

## Do Not Call

以下情况禁止调用：

- 仅查询项目 / 报价 / 进度（使用 outsource_query）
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
- `award_order`：**对项目下已有报价定标下单，生成项目生产工单**。所需参数：
  - `payload.projectNo`（必填）：项目号，例如 `E26-0006`
  - `payload.supplierName`（必填）：加工商公司名称（全称或简称均可，后端按模糊匹配找报价）
  - 可选 `payload.quotationId`：明确指定某条报价的 ID（用户提到"报价 #123"时使用）
  - **不需要工单号**，工单号是定标后才生成的产物
- `material_ship`：为项目/工单录入原料发货；可选 `trackingNo`、`logisticsCompany`。
- `product_receipt`：确认最新成品发货单的到货/收货。

## Payload Rules

- `payload.projectNo` 必填，例如 `E26-0001`。
- `award_order` 必须包含 `payload.supplierName`（公司名称），除非用户明确给出 `quotationId`。
- `batch_inquiry` 可选 `supplierIds`、`deadline`、`title`、`maxSuppliers`。
- 写操作默认 `confirm=true`。

## 错误纠正

**以下情况是错误的，必须避免**：

- ❌ 用户说"给 E26-0006 下单 XX公司"，AI 回复"需要指定委外工单号或批次号"
  - **正确**：直接调用 award_order，传 projectNo=E26-0006, supplierName=XX公司
- ❌ 用户只给项目号 + 加工商名，AI 要求"补充工单号"
  - **正确**：award_order 不需要工单号
- ❌ 把"下单"误认为需要查询老的 outsource_order 表
  - **正确**：所有委外业务都基于 `entrust_project`（项目），不再有"老的委外工单"概念
