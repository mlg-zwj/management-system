# BOM 第三阶段开发说明与测试说明

## 1. 文档目的

本文档用于说明 BOM 完善第三阶段的实际开发内容、关键实现方案、测试范围、测试步骤与验收口径，作为开发自检、测试执行和后续复盘的统一依据。

第三阶段对应 [BOM完善.md](./BOM完善.md) 中的“采购闭环回写”，核心目标是把 BOM 与采购申请、采购订单、物料入库之间的状态联动从“前端松散带字段”提升为“后端统一回写和统一统计”。

## 2. 阶段目标

第三阶段的目标不是单纯增加几个报表字段，而是建立 BOM 的采购闭环，让系统能回答下面几个问题：

- 某条 BOM 是否已经进入采购流程
- 某条 BOM 当前处于待采购、已请购、已下单、部分到货还是已满足
- 某条采购申请、采购订单、入库记录是否能追溯到对应的 BOM
- 当采购申请取消、订单删除、入库删除、分配删除时，BOM 状态是否能够正确回滚

## 3. 本次开发范围

本次第三阶段实际落地范围如下：

- 采购申请明细创建后，BOM 采购状态自动进入请购链路
- 采购申请明细编辑、删除后，BOM 采购状态自动重算
- 采购申请整单取消、删除后，BOM 采购状态自动回滚
- 采购订单新增、编辑、删除时，同步更新采购申请明细跟踪状态与 BOM 采购状态
- 采购订单仅允许基于已审批或采购中的采购申请生成
- 物料入库后，同步更新采购订单明细、采购申请明细、BOM 采购状态
- 入库删除或修改时，先回滚分配，再回滚 BOM 分配量与缺料量
- BOM 采购进度报表、待采购报表统一排除“已取消采购申请”

不在本次落地范围内的内容：

- 一个采购申请明细对应多个 BOM 的中间关系表
- 完整的 BOM 持久化枚举字段 `purchase_status`
- 采购订单手工录入场景下的多 BOM 汇总映射
- 齐套状态 `material_complete` 的自动联动闭环

## 4. 影响文件

### 4.1 后端核心文件

- `ruoyi-fastapi-backend/module_admin/service/purchase_request_service.py`
- `ruoyi-fastapi-backend/module_admin/service/purchase_request_detail_service.py`
- `ruoyi-fastapi-backend/module_admin/service/purchase_order_service.py`
- `ruoyi-fastapi-backend/module_admin/service/material_inbound_service.py`
- `ruoyi-fastapi-backend/module_admin/service/inbound_allocation_service.py`
- `ruoyi-fastapi-backend/module_admin/dao/bom_dao.py`

### 4.2 前端关联文件

- `ruoyi-fastapi-frontend/src/views/purchase/request/index.vue`
- `ruoyi-fastapi-frontend/src/views/purchase/order/index.vue`
- `ruoyi-fastapi-frontend/src/views/warehouse/inbound/index.vue`
- `ruoyi-fastapi-frontend/src/views/system/bom/index.vue`
- `ruoyi-fastapi-frontend/src/views/system/mold/detail.vue`

## 5. 设计说明

### 5.1 采购链路主键策略

当前第三阶段采用以下关联策略：

- `purchase_request_detail.id` 是采购申请明细主键
- `purchase_order_detail.request_detail_id` 是采购订单追溯采购申请的主关联字段
- `purchase_order_detail.bom_id` 在“单 BOM 来源”场景下保留
- `material_inbound_detail.order_detail_id` 是入库追溯采购订单的主关联字段
- `material_inbound_detail.bom_id` 用于入库后回写 BOM 采购状态

当前实现默认覆盖的是“从 BOM 缺料直接发起采购申请”的场景，也就是一条采购申请明细通常对应一条 BOM。

### 5.2 BOM 采购状态的实现方式

当前没有给 `bom` 表新增持久化的 `purchase_status` 枚举字段，而是采用“基础字段持久化 + 报表动态推导”的方式：

- 持久化字段：
  - `bom.is_purchased`
  - `bom.purchase_id`
- 动态统计字段：
  - `requested_quantity`
  - `ordered_quantity`
  - `inbound_quantity`
- 服务层推导展示状态：
  - `待采购`
  - `已请购`
  - `已下单`
  - `部分到货`
  - `已满足`
  - `库存充足`

这样做的优点是兼容当前数据结构，缺点是状态机不是数据库级强约束，后续如果业务继续扩大，建议补真实枚举字段或状态流水表。

### 5.3 取消申请的统计口径

本次补齐了一个关键口径：

- 已取消采购申请 `purchase_request.status = 4` 不再计入 BOM 的请购量统计

也就是说，以下场景现在会正确回滚：

1. 创建采购申请明细后，BOM 显示“已请购”
2. 取消采购申请后，若没有订单和入库承接，该 BOM 会退回“待采购”

## 6. 详细开发说明

### 6.1 采购申请阶段

#### 6.1.1 采购申请单

采购申请单本身负责单头管理，包括：

- 申请单号生成
- 审批
- 取消
- 删除

其中第三阶段相关增强点为：

- 删除采购申请前，先校验明细是否已被采购订单引用
- 取消采购申请后，统一重算关联 BOM 的采购状态
- 删除采购申请后，统一重算关联 BOM 的采购状态

#### 6.1.2 采购申请明细

采购申请明细是 BOM 进入采购闭环的第一落点。

本次增强点如下：

- 新增采购申请明细后，立即同步 BOM 采购状态
- 编辑采购申请明细后，重算原 BOM 和新 BOM 的采购状态
- 删除采购申请明细前，先校验是否已经生成采购订单
- 删除采购申请明细后，重算关联 BOM 的采购状态
- 采购申请明细保留跟踪字段：
  - `ordered_quantity`
  - `inbound_quantity`
  - `status`

状态含义如下：

- `0` 待采购
- `1` 部分下单
- `2` 已下单
- `3` 部分入库
- `4` 已完成

### 6.2 采购订单阶段

采购订单阶段的目标是把采购申请和 BOM 推进到“下单”状态。

本次实现包括：

- 根据 `request_detail_id` 校验采购申请明细是否存在
- 校验关联采购申请是否已审批通过或已进入采购中
- 自动从申请明细补齐订单明细的物料、模具、零件、BOM 快照
- 编辑订单时，如果订单明细已经发生入库，则禁止直接修改
- 删除订单时，如果订单明细已经发生入库，则禁止删除
- 订单新增、编辑、删除后，统一同步：
  - 采购申请明细跟踪状态
  - BOM 采购状态

### 6.3 入库阶段

入库阶段的目标是把“下单”推进为“到货”，并触发库存与 BOM 的后续联动。

本次实现包括：

- 根据采购订单明细自动补齐入库明细中的 `bom_id`
- 校验入库数量不能超过订单剩余可入库数量
- 入库新增、编辑、删除后，统一同步：
  - 采购订单明细 `inbound_quantity/status`
  - 采购申请明细 `ordered_quantity/inbound_quantity/status`
  - BOM 采购状态
- 入库编辑、删除前，先清理相关分配并回滚 BOM 分配量

### 6.4 入库分配阶段

入库分配负责把某批到货物料具体分配到哪条 BOM。

本次实现包括：

- 分配时增加 `bom.allocated_quantity`
- 分配时减少 `bom.shortage_quantity`
- 删除分配时反向回滚 BOM 的已分配量和缺料量
- 删除入库时先删除分配，避免 BOM 累计数据脏写

注意：

- 当前 BOM 主报表中的缺口统计仍以“需求量 - 当前库存”为主口径
- `allocated_quantity` 和分配后 `shortage_quantity` 更适合在分配视图和回滚校验中使用
- 若后续希望主报表也反映“已到货但未分配/已分配”的精确缺口，建议第四阶段统一调整缺口公式

## 7. 关键业务流

### 7.1 主流程

1. BOM 缺料
2. 从 BOM 发起采购申请
3. 采购申请审批通过
4. 从采购申请生成采购订单
5. 根据采购订单执行物料入库
6. 根据入库明细执行入库分配
7. BOM 报表、采购进度、待采购报表同步更新

### 7.2 回滚流程

1. 删除采购申请明细
2. 取消采购申请
3. 删除采购订单
4. 编辑入库单
5. 删除入库单
6. 删除分配记录

这些回滚动作都应最终影响 BOM 的采购状态、分配量和缺料量。

## 8. 测试说明

### 8.1 测试目标

验证第三阶段是否满足以下要求：

- BOM 能正确进入采购链路
- BOM 能正确随着申请、订单、入库推进
- BOM 能正确随着取消、删除、回滚而回退
- 采购进度报表和待采购报表口径一致
- 后端拦截逻辑能阻止非法删除和非法修改

### 8.2 测试环境建议

- 后端：本地或测试环境最新代码
- 前端：与后端对应版本
- 数据库：准备一套存在 BOM 缺料的测试数据
- 测试账号：具备 BOM、采购申请、采购订单、物料入库、入库分配操作权限

### 8.3 前置数据准备

建议准备如下测试数据：

- 至少 1 条缺料 BOM
- 对应物料库存不足
- 对应模具、零件、物料主数据完整
- 至少 1 条未进入采购流程的 BOM
- 至少 1 条已发生请购或下单的 BOM，用于回归比对

推荐确认字段：

- `bom.quantity > material.stock_quantity`
- `bom.shortage_quantity > 0`
- `bom.is_purchased = 0`

## 9. 测试场景与步骤

### 9.1 主流程测试

#### 用例 1：BOM 发起采购申请

步骤：

1. 打开 BOM 管理页或模具详情页
2. 选择一条 `shortageQuantity > 0` 的 BOM
3. 发起采购申请并保存申请单与申请明细
4. 查询采购申请明细列表
5. 查询 BOM 采购进度报表

预期：

- 采购申请明细成功落库
- 申请明细带有正确的 `bomId`
- BOM 采购进度报表出现该条 BOM
- 该条 BOM 状态显示为 `已请购`

#### 用例 2：审批采购申请后创建采购订单

步骤：

1. 对上一步创建的采购申请执行审批通过
2. 进入采购订单页面，基于该采购申请生成订单
3. 查询采购订单明细
4. 查询采购申请明细列表
5. 查询 BOM 采购进度报表

预期：

- 订单明细保留 `requestDetailId`
- 单 BOM 场景下，订单明细带有 `bomId`
- 采购申请明细 `orderedQuantity` 增加
- 采购申请明细状态更新为 `部分下单` 或 `已下单`
- BOM 状态更新为 `已下单`

#### 用例 3：执行物料入库

步骤：

1. 根据采购订单创建入库单
2. 填写入库数量并保存
3. 查询采购订单明细
4. 查询采购申请明细
5. 查询 BOM 采购进度报表

预期：

- 入库明细带有 `orderDetailId`
- 入库明细带有 `bomId`
- 采购订单明细 `inboundQuantity` 增加
- 采购订单明细状态变更为 `部分入库` 或 `已完成`
- 采购申请明细 `inboundQuantity` 增加
- BOM 状态更新为 `部分到货` 或 `已满足`

#### 用例 4：执行入库分配

步骤：

1. 对已入库明细执行入库分配
2. 分配到具体 BOM
3. 查看 BOM 分配信息

预期：

- `allocatedQuantity` 增加
- 分配视图中的 BOM `shortageQuantity` 下降
- 删除该分配时，数量能够正确回滚

### 9.2 拦截与回滚测试

#### 用例 5：未审批申请禁止生成订单

步骤：

1. 新建采购申请但不审批
2. 直接尝试创建采购订单

预期：

- 后端拦截
- 返回明确错误提示

#### 用例 6：已生成订单后禁止删除申请明细

步骤：

1. 先完成申请审批和订单创建
2. 尝试删除对应采购申请明细

预期：

- 后端拦截
- 不允许删除

#### 用例 7：已发生入库后禁止删除订单

步骤：

1. 先完成采购订单和物料入库
2. 尝试删除采购订单

预期：

- 后端拦截
- 不允许删除

#### 用例 8：取消采购申请后的 BOM 回滚

步骤：

1. 创建采购申请明细，但不生成采购订单
2. 取消采购申请
3. 查看 BOM 报表

预期：

- 该申请不再计入 `requestedQuantity`
- BOM 状态从 `已请购` 回退为 `待采购`

#### 用例 9：删除采购申请后的 BOM 回滚

步骤：

1. 创建采购申请及申请明细，但不下单
2. 删除采购申请
3. 查看 BOM 报表

预期：

- 申请明细被删除
- BOM 请购量归零
- BOM 状态恢复为 `待采购`

#### 用例 10：删除入库单后的回滚

步骤：

1. 先完成订单、入库、分配
2. 删除该入库单
3. 分别查看库存、订单明细、申请明细、BOM

预期：

- 相关批次库存回滚
- 订单明细入库量回滚
- 申请明细入库量回滚
- BOM 分配量回滚
- BOM 采购状态重新计算

## 10. 数据核对点

建议重点核对以下接口返回结果：

- `/purchase/request/detail/list?requestId=xxx`
- `/purchase/order/detail/list/{orderId}`
- `/system/bom/report/purchase-progress`
- `/system/bom/report/pending-purchase`

建议重点核对以下字段：

- `requestDetailId`
- `bomId`
- `requestedQuantity`
- `orderedQuantity`
- `inboundQuantity`
- `purchaseStatus`
- `allocatedQuantity`
- `shortageQuantity`

## 11. 静态验证结果

本次代码调整后，已完成以下静态验证：

- 第三阶段相关后端 Python 文件 `py_compile` 通过

本次文档编写时，尚未完成完整的真实业务流回归测试，因此建议测试同学按本文第 9 节逐项执行。

## 12. 已知限制

当前第三阶段仍有以下边界：

- 当前方案主要适用于“一条申请明细对应一条 BOM”的场景
- 若后续存在“按物料汇总缺料发起采购”的场景，`bomId` 不应强绑单条 BOM
- 多 BOM 共用一条申请明细时，建议新增中间关系表，例如：
  - `purchase_request_detail_bom`
  - 字段建议：`request_detail_id`、`bom_id`、`required_qty`
- 当前 `purchaseStatus` 仍为服务层动态推导，不是数据库持久化枚举字段

## 13. 后续建议

建议下一步优先推进以下事项：

1. 把第四阶段“入库回写与齐套自动联动”继续补齐
2. 明确主报表是否要把“已分配量”纳入缺口公式
3. 设计多 BOM 对应单采购申请明细的关系表方案
4. 如采购链路继续复杂化，再补 BOM 持久化状态枚举或状态流水表

## 14. 总结

第三阶段的核心价值在于：BOM 已不再只是静态物料台账，而是开始具备“请购、下单、到货、分配、回滚”这一整条采购闭环的业务驱动能力。

本阶段完成后，系统至少应具备以下基础能力：

- 从 BOM 发起采购
- 从采购申请追溯到采购订单
- 从采购订单追溯到入库
- 从入库分配回写到 BOM
- 在删除、取消、回滚场景下保持数据一致

这为后续第四阶段的齐套联动和第五阶段的业务视图优化提供了稳定基础。
