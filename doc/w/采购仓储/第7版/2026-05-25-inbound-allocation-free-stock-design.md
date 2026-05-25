# 入库分配与空闲料设计方案

## 背景

当前 `/warehouse/material` 页面中的“零件编号”与 `/design/order` 设计订单明细中的“编码”是同一业务标识。物料入库后，现有 `/warehouse/inboundAllocation` 页面已经支持把入库明细分配到目标需求，但候选需求主要按 `material_id` 查询，约束粒度不够。

钢料、专用件、设计订单物料不能只按物料主数据分配。实际业务应以“这块料属于哪套模具、哪个零件”为核心判断，否则同材质、同规格或同物料编号的料可能被分到错误订单。

同时，入库后可能出现以下情况：

- 入库数量大于实际需求，存在余料。
- 零件变更、取消或需求减少，原归属不再成立。
- 尺寸、质量或加工状态有问题，但仍可作为其他用途库存。
- 已分配物料用不完，需要释放为可再利用库存。

因此需要在现有入库分配体系上增加“空闲料”口径。

## 目标

1. 入库分配以 `模具编号 + 零件编号` 作为专料主约束。
2. 防止同物料、同材质、同规格但不同模具或不同零件之间误分配。
3. 支持把未使用、未分配或已释放的余料设为空闲料。
4. 空闲料保留原始来源追溯，但不再占用原设计订单、BOM 或物料需求缺口。
5. 空闲料后续可被人工再分配，但必须重新确认目标需求。

## 现有基础

### `/warehouse/material`

物料页展示和维护物料、钢料需求、库存身份相关信息。现有字段已经能承载部分业务口径：

- `material_id`
- `material_no`
- `material_name`
- `mold_no`
- `board_part_code`
- `board_part_name`
- `inventory_identity_key`
- `ownership_mode`
- `stock_quantity`

其中 `board_part_code` 就是需要与设计订单编码对齐的“零件编号”。

### `/warehouse/inboundAllocation`

入库分配页目前展示待分配入库明细，并写入 `inbound_allocation`。现有字段包括：

- `inbound_detail_id`
- `material_id`
- `material_no`
- `allocated_quantity`
- `mold_id`
- `mold_no`
- `bom_id`
- `material_requirement_id`
- `batch_no`
- `source_type`
- `ownership_mode_snapshot`

这些字段可以继续作为分配链路主记录。

### 库存批次

`material_batch` 已经保存：

- `inbound_detail_id`
- `material_requirement_id`
- `board_part_code`
- `inventory_identity_key`
- `remaining_quantity`
- `assigned_quantity`
- `unassigned_quantity`
- `assignment_status`
- `status`

因此空闲料不需要另建一套库存主表，可以以批次状态和追溯字段承载。

## 核心规则

### 1. 专料分配主约束

对于设计订单导入的钢料、专用件，入库分配候选目标必须同时满足：

- `mold_no` 一致。
- `board_part_code` 一致。
- `material_id` 或物料身份一致。
- `inventory_identity_key` 一致，或规格、长宽高、材质等身份字段一致。
- 目标需求仍有未满足缺口。

页面展示上，应把“模具编号”和“零件编号”放在分配弹窗的醒目位置，避免仓库人员只看物料名称或规格。

### 2. 通用料分配例外

五金、辅料、标准件等通用物料可以继续按 `material_id` 分配，但必须由物料分类或归属方式明确标识为通用库存。

建议规则：

- 钢料、项目定制料：默认专料约束。
- 五金、辅料、包装、办公用品：默认通用库存。
- 共料或拼料板：按 `shared_group_code` 或共料规则约束，不按单个零件编号硬切。

### 3. 空闲料定义

空闲料是“有库存、可追溯来源、但当前不占用任何原始需求缺口”的物料。

空闲料不是普通待分配料。普通待分配料仍属于当前入库明细的正常分配流程；空闲料表示已从原来的模具/零件需求约束中释放。

### 4. 可转空闲的条件

以下情况允许转为空闲料：

- 入库明细存在 `unassigned_quantity > 0`。
- 分配记录未被工单领料、预占或消耗。
- 已分配数量中有可释放余量。
- 设计变更、订单取消、需求减少导致原目标不再需要。
- 检验异常但仍允许作为降级库存使用。

以下情况不允许直接转空闲：

- 分配记录已被工单领料。
- 分配记录已被工单消耗。
- 批次状态为 `depleted`。
- 物料被质量冻结或业务锁定，且未解除锁定。

### 5. 转空闲后的行为

转为空闲料后：

- 不再计入原 BOM、原物料需求、原设计订单的已分配数量。
- 不再推动原模具齐套。
- 仍计入仓库库存。
- 保留原入库单、原批次、原模具编号、原零件编号。
- 需要记录转空闲原因。
- 后续使用时必须走“空闲料再分配”。

## 状态模型

建议扩展 `assignment_status`，不要只用 `unassigned_quantity` 推断空闲料。

| 状态 | 含义 | 是否占用需求 | 是否可再分配 |
| --- | --- | --- | --- |
| `pending_allocation` | 待分配 | 否 | 是，按原约束分配 |
| `partially_allocated` | 部分分配 | 部分占用 | 是，剩余量按原约束分配 |
| `fully_allocated` | 已分配 | 是 | 否 |
| `auto_assigned` | 自动归属 | 是 | 否，除非先释放 |
| `free_stock` | 空闲料 | 否 | 是，需人工选择目标 |
| `abnormal_free_stock` | 异常空闲料 | 否 | 是，但需提示异常原因 |
| `locked` | 锁定 | 否或保持原状 | 否 |
| `scrapped` | 报废 | 否 | 否 |

`material_batch.status` 继续表达库存可用性：

- `available`
- `locked`
- `depleted`

`assignment_status` 表达归属分配状态，两者不要混用。

## 页面方案

### `/warehouse/inboundAllocation`

#### 待分配入库明细

增加或强化显示：

- 模具编号
- 零件编号
- 零件名称
- 规格/尺寸
- 归属方式
- 分配状态
- 可分配数量

“入库分配”按钮只对普通待分配料可用。

#### 分配弹窗

候选目标列表默认只展示同 `mold_no + board_part_code` 的需求。

弹窗顶部展示当前入库明细：

- 入库单号
- 批次号
- 模具编号
- 零件编号
- 物料/材质
- 规格
- 可分配数量

如果用户需要跨零件分配，不能在普通分配流程里直接做，应先转空闲料，再从空闲料流程重新选择目标。

#### 转空闲料动作

在待分配明细行增加“转空闲料”。

可操作数量：

- 默认等于 `unassigned_quantity`。
- 如果要释放已分配量，需要从分配记录列表里选择可释放记录。

弹窗字段：

- 转空闲数量。
- 原因类型：余料、设计变更、订单取消、质量异常、手工调整。
- 备注。
- 是否标记为异常空闲料。

提交后刷新：

- 入库明细分配状态。
- 批次状态。
- 入库分配记录。
- BOM 缺料与模具齐套状态。

### `/warehouse/material`

物料页需要能识别空闲料。

建议增加筛选项：

- 全部
- 专料库存
- 待分配
- 空闲料
- 异常空闲料
- 锁定/不可用

列表中展示：

- 当前归属状态。
- 原模具编号。
- 原零件编号。
- 空闲数量。
- 空闲原因。

对空闲料提供操作：

- 再分配。
- 锁定。
- 报废。
- 查看来源。

“再分配”不应自动按 `material_id` 匹配全部需求。应展示候选目标并提示：

- 同模具同零件优先。
- 同规格同材质但不同零件需要人工确认。
- 异常空闲料需要显示异常原因。

## 后端方案

### 分配候选查询

当前候选需求不应只接收 `material_id`。

建议新增查询参数：

- `inbound_detail_id`
- `material_id`
- `mold_no`
- `board_part_code`
- `inventory_identity_key`
- `include_free_stock_targets`

普通入库分配时：

- 以后端根据 `inbound_detail_id` 读取入库明细。
- 自动取 `mold_no`、`board_part_code`、`inventory_identity_key`。
- 候选需求按这些字段过滤。

空闲料再分配时：

- 可放宽 `mold_no + board_part_code`。
- 必须保留物料身份和规格约束。
- 返回候选时标记匹配等级。

匹配等级建议：

- `exact`：同模具、同零件、同库存身份。
- `same_identity`：同库存身份，不同模具或零件。
- `same_material`：同物料但库存身份不完全一致，需要警告。

### 分配写入

普通分配继续写 `inbound_allocation`。

新增校验：

- 入库明细不是空闲料时，目标需求必须匹配 `mold_no + board_part_code`。
- 分配数量不能超过可分配数量。
- 已锁定、报废、耗尽批次不能分配。
- 被工单预占或领用的数量不能释放。

### 转空闲料服务

建议新增服务方法：

`release_inbound_detail_to_free_stock`

输入：

- `inbound_detail_id`
- `quantity`
- `reason_type`
- `remark`
- `abnormal_flag`

处理：

1. 锁定入库明细和相关分配记录。
2. 校验可释放数量。
3. 对未分配数量，直接把对应批次数量标记为 `free_stock` 或 `abnormal_free_stock`。
4. 对已分配数量，先删除或冲销未被工单占用的 `inbound_allocation`。
5. 更新 `material_inbound_detail.assigned_quantity`、`unassigned_quantity`、`assignment_status`。
6. 更新 `material_batch.assignment_status`。
7. 刷新 `material.stock_quantity`。
8. 触发 BOM 缺料与模具齐套重算。
9. 写操作日志或释放记录。

### 追溯记录

建议新增轻量追溯表，避免只靠备注追历史。

表名建议：

`material_free_stock_event`

字段：

- `id`
- `material_id`
- `inbound_detail_id`
- `batch_no`
- `source_allocation_id`
- `from_mold_no`
- `from_board_part_code`
- `quantity`
- `event_type`
- `reason_type`
- `remark`
- `created_by`
- `created_at`

事件类型：

- `release_to_free`
- `free_reallocate`
- `free_lock`
- `free_scrap`

## 数据口径

### 原需求缺口

需求缺口只看仍有效的分配记录和入库归属。

转为空闲料后，原需求缺口应恢复。

### 库存数量

空闲料仍计入库存总数。

库存总数不等于可用于任意需求的数量。页面需要区分：

- 专料已归属库存。
- 待分配库存。
- 空闲库存。
- 锁定库存。

### 工单用料

工单优先使用明确分配到目标需求的 `inbound_allocation`。

只有在业务允许时，才使用空闲料作为 `material_stock` 来源。使用空闲料时要写入来源批次，并保留空闲料转用记录。

## 推荐落地顺序

### 第一阶段：收紧普通分配

- `/warehouse/inboundAllocation` 候选需求按 `mold_no + board_part_code` 过滤。
- 分配提交后端增加同样校验。
- 页面显示模具编号、零件编号和库存身份。

### 第二阶段：支持未分配余量转空闲

- 对 `unassigned_quantity` 增加“转空闲料”动作。
- 批次状态支持 `free_stock`、`abnormal_free_stock`。
- `/warehouse/material` 支持空闲料筛选和展示。

### 第三阶段：支持已分配量释放为空闲

- 对未被工单预占、领料、消耗的分配记录允许释放。
- 释放后重算 BOM 缺料和模具齐套。
- 增加释放追溯记录。

### 第四阶段：空闲料再分配

- `/warehouse/material` 增加空闲料再分配入口。
- 候选目标按匹配等级展示。
- 再分配成功后写入新的 `inbound_allocation` 或工单预占来源。

## 验收标准

1. 同一物料下存在多个模具或零件时，普通入库分配只展示同 `模具编号 + 零件编号` 的目标需求。
2. 入库数量大于需求时，超出部分可以转为空闲料。
3. 空闲料不再计入原设计订单或原 BOM 的已分配数量。
4. 原需求被释放后，缺料数量和模具齐套状态能正确回滚。
5. 空闲料在 `/warehouse/material` 中可筛选、可追溯来源。
6. 被工单预占、领用或消耗的数量不能转空闲。
7. 空闲料再分配必须人工确认目标，不能无约束按 `material_id` 自动吃库存。

## 结论

普通入库分配应坚持 `模具编号 + 零件编号` 主约束，保证设计订单物料不会串料。

空闲料应作为“已释放归属的库存状态”处理，而不是简单的未分配数量。它保留原来源追溯，但不占用原需求；后续再使用时必须重新分配或人工确认。这样既能保证专料专用，又能处理余料复用和异常料流转。
