# BOM 第四阶段开发说明

## 1. 文档目的

本文档用于说明 BOM 完善第四阶段“入库回写与齐套自动联动”的实际开发结果、核心实现方案、触发链路、验证方式与当前边界，便于后续联调、测试和继续迭代。

第四阶段对应 [BOM完善.md](./BOM完善.md) 中的“第四阶段：入库回写与齐套自动联动”，目标是把 BOM 缺料状态与模具齐套状态从“局部手工维护”升级为“由 BOM、入库、分配共同驱动的自动联动”。

## 2. 阶段目标

本阶段目标聚焦在两个问题：

- 入库、分配、BOM 变更后，BOM 缺料数量能够自动重算
- 某模具下全部 BOM 满足后，`mold.material_complete` 能自动更新

对应验收口径为：

- BOM 新增、编辑、删除后，缺料与齐套状态同步刷新
- 入库新增、编辑、删除后，缺料与齐套状态同步刷新
- 入库分配新增、删除、回滚后，缺料与齐套状态同步刷新
- 排产等模块可直接读取正确的 `material_complete`

## 3. 本次实际开发范围

本次第四阶段已落地内容如下：

- 将 `bom.shortage_quantity` 明确作为 BOM 缺料业务结果字段
- 为 BOM 新增统一的 shortage/material_complete 重算服务入口
- BOM 列表、详情、报表统一优先读取持久化的 `shortage_quantity`
- BOM 新增、编辑、删除后自动触发缺料与齐套重算
- 物料入库新增、编辑、删除后自动触发相关 BOM 与模具重算
- 入库分配新增、删除、入库回滚时自动触发相关 BOM 与模具重算
- 手动“物料齐套检查”改为读取 BOM 当前缺料口径，不再单独按库存重复计算

本阶段未扩展的新内容：

- 更细粒度的“库存预占”或“按物料总量在多条 BOM 间分摊”算法
- 采购取消单独触发 shortage 的新规则
- 基于关键物料的差异化齐套判定

## 4. 核心实现说明

### 4.1 统一重算入口

在 `BomService` 中补充了以下统一重算方法：

- `sync_bom_shortage_by_bom_ids`
- `sync_bom_shortage_by_material_ids`
- `sync_mold_material_complete_by_mold_ids`
- `sync_bom_and_mold_material_complete_by_material_ids`
- `sync_bom_and_mold_material_complete_by_bom_ids`

业务服务不再分别手工维护 `shortage_quantity` 和 `material_complete`，而是只更新自己的原始业务字段，例如：

- BOM 自身需求量
- BOM 已分配量
- 物料库存
- 入库明细

随后统一回调 `BomService` 进行结果重算。

### 4.2 BOM 缺料重算口径

当前第四阶段采用如下缺料公式：

`fulfilled_quantity = max(stock_quantity, inbound_quantity, allocated_quantity)`

`shortage_quantity = max(0, quantity - fulfilled_quantity)`

其中：

- `stock_quantity` 来自物料主数据当前库存
- `inbound_quantity` 来自 `material_inbound_detail` 按 `bom_id` 汇总的到货量
- `allocated_quantity` 来自 BOM 自身累计分配量

本阶段这样处理的原因是：

- 能让入库、分配都实质性影响 BOM 缺料
- 能避免直接把库存、入库、分配三者简单相加导致的明显双重计算
- 能在当前数据结构不新增复杂预占表的前提下完成自动联动

### 4.3 模具齐套口径

模具齐套统一按“该模具下全部 BOM 是否已满足”判断：

- 若模具下存在 BOM，且所有 BOM 的 `shortage_quantity <= 0`，则认为已齐套
- 否则认为未齐套

状态写回规则：

- 齐套时：`mold.material_complete = 1`
- 齐套时：`mold.material_complete_date` 保留原值，若为空则写入当前时间
- 不齐套时：`mold.material_complete = 0`
- 不齐套时：清空 `mold.material_complete_date`

这与 `BOM完善.md` 中“首版建议先按全量 BOM 判断”的口径保持一致。

### 4.4 触发链路

当前已接入的自动联动触发点如下：

#### 1. BOM 维护

- 新增 BOM 后重算该 BOM 缺料，并重算对应模具齐套状态
- 编辑 BOM 后重算当前 BOM，并同步重算旧模具和新模具的齐套状态
- 删除 BOM 后重算受影响模具的齐套状态

#### 2. 物料入库

- 新增入库后，刷新批次库存，再按受影响 `material_id` 重算相关 BOM 与模具
- 编辑入库后，先回滚相关分配，再刷新批次库存，再按受影响 `material_id` 重算
- 删除入库后，先回滚相关分配，再刷新批次库存，再按受影响 `material_id` 重算

#### 3. 入库分配

- 新增分配时，只更新 `bom.allocated_quantity`，随后统一重算 shortage 与齐套状态
- 删除分配时，只回滚 `bom.allocated_quantity`，随后统一重算 shortage 与齐套状态
- 入库编辑/删除引发的分配回滚，同样复用这套重算逻辑

#### 4. 手动齐套检查

- 手动齐套检查明细改为读取 BOM 当前 `shortageQuantity`
- 检查结果只做快照记录，不再单独写一套库存差值算法
- 检查完成后，再调用统一模具齐套同步逻辑，确保快照结果与正式状态一致

## 5. 影响文件

本阶段核心涉及以下文件：

- `ruoyi-fastapi-backend/module_admin/dao/bom_dao.py`
- `ruoyi-fastapi-backend/module_admin/service/bom_service.py`
- `ruoyi-fastapi-backend/module_admin/service/material_inbound_service.py`
- `ruoyi-fastapi-backend/module_admin/service/inbound_allocation_service.py`
- `ruoyi-fastapi-backend/module_admin/service/material_check_service.py`

## 6. 验证说明

### 6.1 已完成静态验证

本次修改后，已对以下文件执行 `python -m py_compile`，结果通过：

- `module_admin/dao/bom_dao.py`
- `module_admin/service/bom_service.py`
- `module_admin/service/material_inbound_service.py`
- `module_admin/service/inbound_allocation_service.py`
- `module_admin/service/material_check_service.py`

### 6.2 建议回归场景

建议测试时至少覆盖以下场景：

1. 新增一条缺料 BOM，确认 `shortage_quantity` 自动生成，模具未齐套
2. 对同物料执行入库，确认相关 BOM 缺料下降
3. 对已入库明细执行分配，确认 `allocated_quantity` 增加且 BOM 缺料同步重算
4. 删除分配，确认 `allocated_quantity` 回滚且 BOM 缺料同步回滚
5. 删除入库，确认库存、分配、BOM 缺料、模具齐套状态整体回滚
6. 让某模具下全部 BOM 缺料归零，确认 `material_complete = 1`
7. 再制造一条缺料，确认 `material_complete` 能恢复为 `0`
8. 执行手动齐套检查，确认检查明细与 BOM 当前缺料口径一致

## 7. 已知限制

当前第四阶段仍有以下边界：

- 缺料重算尚未实现“同物料在多条 BOM 间按总库存精确分摊”
- 当前公式更适合解决自动联动和状态一致性问题，不等同于严格的物料预占模型
- 若同一物料被多条 BOM 同时使用，汇总报表中的缺口含义仍需结合业务口径理解

## 8. 后续建议

建议下一步优先考虑以下优化：

1. 如果后续需要更精确的共料计算，新增“物料预占/分摊”模型
2. 评估是否把 shortage 重算下沉为更明确的领域服务或任务队列
3. 在前端增加“齐套状态变化原因”或“缺料重算来源”辅助展示
4. 在第五阶段中把 `material_complete` 更完整地接入排产和驾驶舱视图

## 9. 总结

第四阶段完成后，BOM 的缺料状态与模具齐套状态已经从分散的手工更新，收口为以 `BomService` 为中心的统一自动联动逻辑。

这意味着系统现在已经具备：

- 入库驱动 BOM 缺料变化
- 分配驱动 BOM 缺料变化
- BOM 缺料驱动模具齐套变化
- 回滚动作驱动状态恢复

这为后续第五阶段的模具详情页与业务视图优化提供了更稳定的基础数据。
