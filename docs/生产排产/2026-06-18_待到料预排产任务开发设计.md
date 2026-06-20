# 待到料预排产任务开发设计

## 背景

当前预排产和正式排产都使用 `D:\mold-scheduling` 的工单/订单池。该池的数据主要来自 ERP 正式工单同步，而 ERP 正式工单需要物料齐套后才能下达。因此，当模具和零件已经有工艺路线、加工工时，但仓库物料未齐套时，排产系统看不到这些加工任务，无法提前做预排产。

目标是让计划员在物料未齐套时也能提前预排产，并和预排产页面已有的 `待到料` 状态对齐。

## 结论

新增一种 ERP 发起的计划层单据：`预排产任务`。

它可以被页面称为 `预排产工单`，但代码和数据语义上不要等同于正式生产工单。它只用于排产系统提前测算，不进入生产执行链路。

| 对象 | 生成条件 | 是否要求物料齐套 | 是否允许领料/报工 | 是否进入正式排产回写 |
| --- | --- | --- | --- | --- |
| 正式工单 | 齐套、工艺和生产条件满足 | 是 | 是 | 是 |
| 预排产任务 | 模具/零件有工艺路线和工时 | 否 | 否 | 否，直到转正式工单 |

## 业务流程

1. ERP 中模具和零件主数据维护完成。
2. 零件存在 `part.process_id`，对应 `process_operation` 有工序、顺序、加工工时和预留工时。
3. 计划员在 ERP 或排产入口点击 `下达预排产`。
4. ERP 生成 `预排产任务`，初始物料状态为 `待到料`。
5. ERP 将任务同步到 `D:\mold-scheduling`。
6. 排产系统的预排产页面能在工单下拉中看到该任务。
7. 计划员选择该任务，物料状态默认 `待到料`，填写或同步预计到料时间后生成预排产方案。
8. 物料齐套后，ERP 再生成正式工单。
9. 正式工单关联原预排产任务，可以复用预排产结果或重新排产。
10. 原预排产任务标记为 `已转正式工单` 或 `已失效`，避免重复排产。

## 状态设计

### ERP 预排产任务状态

建议新增状态字段，避免复用正式工单 `status`。

| 状态 | 含义 |
| --- | --- |
| `pending_material` | 待到料，允许预排产，不允许执行 |
| `preplanned` | 已生成预排产方案 |
| `converted` | 已转正式工单 |
| `discarded` | 已废弃 |
| `expired` | 已失效，通常由工艺/数量/交期变化触发 |

### 排产系统物料状态映射

预排产任务同步到排产系统时，默认映射到已有预排产字段：

| ERP 预排产任务 | 排产预排产字段 |
| --- | --- |
| `pending_material` | `material_status = pending` |
| 预计到料时间 | `material_eta` |
| 实际到料时间 | `material_arrival_at` |

`material_status = pending` 只影响预排产模式、风险和开工窗口，不代表禁止预排产。

## 数据模型

### ERP 建议新增表

表名建议：`production_preplan_order`。

核心字段：

| 字段 | 说明 |
| --- | --- |
| `id` | 主键 |
| `preplan_no` | 预排产任务号，例如 `PP202606170001` |
| `project_id` / `project_no` | 项目 |
| `mold_id` / `mold_no` | 模具 |
| `part_id` / `part_no` / `part_name` | 零件 |
| `quantity` | 计划数量 |
| `process_id` / `process_name` | 工艺路线 |
| `planned_due_time` | 计划交期或目标完工时间 |
| `material_status` | `pending_material` 等 |
| `material_eta` | 预计到料时间 |
| `converted_work_order_id` | 转正式工单后的关联 |
| `converted_work_order_no` | 转正式工单后的编号 |
| `remote_demand_name` | 排产系统 `demand.name` |
| `remote_sync_status` | 同步状态 |
| `remote_sync_message` | 同步错误信息 |
| `created_by` / `created_at` | 审计字段 |
| `updated_by` / `updated_at` | 审计字段 |
| `is_deleted` | 软删除 |

### 是否复用正式工单表

不建议复用 `work_order` 表。

原因：

1. 正式工单已经承载领料、报工、库存预占和生产执行。
2. 为预排产放开齐套限制会污染正式生产链路。
3. 后续转正式工单时需要保留预排产历史，单独建表更清晰。

## ERP 改造点

### 后端

新增模块建议：

- `module_admin/entity/do/production_preplan_order_do.py`
- `module_admin/entity/vo/production_preplan_order_vo.py`
- `module_admin/dao/production_preplan_order_dao.py`
- `module_admin/service/production_preplan_order_service.py`
- `module_admin/controller/production_preplan_order_controller.py`

建议接口：

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/production/preplanOrder/candidates` | 查询可下达预排产的模具/零件 |
| `POST` | `/production/preplanOrder/generate` | 批量生成预排产任务 |
| `GET` | `/production/preplanOrder/list` | 查询预排产任务 |
| `POST` | `/production/preplanOrder/sync/{id}` | 手动同步到排产系统 |
| `POST` | `/production/preplanOrder/discard/{id}` | 废弃预排产任务 |
| `POST` | `/production/preplanOrder/convert/{id}` | 物料齐套后转正式工单 |

候选查询条件：

- `part.is_deleted = 0`
- `mold.is_deleted = 0`
- `part.process_id` 非空
- `process_operation` 至少有一条未删除工序
- 工序 `hours` 或面级 `plan_hours` 至少有有效工时
- 不要求 `mold.material_complete = 1`
- 不要求 BOM 齐套

仍然要阻塞的情况：

- 零件没有工艺路线
- 工艺路线没有工序
- 工序没有加工工时
- 零件数量为空或小于等于 0
- 模具/零件已删除
- 同一零件已有未关闭的预排产任务，除非用户选择重新下达

### 同步桥

现有正式工单同步链路可以作为参考，但不要直接调用正式工单生成逻辑。

建议新增同步方法：

- ERP service：`PreplanOrderDbBridgeService.sync_preplan_orders(...)`
- 脚本：扩展 `scripts/work_order_db_bridge.py` 或新增 `scripts/preplan_order_db_bridge.py`

同步到 `D:\mold-scheduling` 的数据：

| 远端表 | 写入内容 |
| --- | --- |
| `item` | 零件号、零件名、类别、尺寸、重量、硬度等 |
| `demand` | 预排产任务号、零件号、数量、交期、模具号、项目号、`source=erp_preplan` |
| `operation_p` | 零件工艺路线、工序顺序、工时、预留工时、工序类型、面别 |
| `operationresource` | 如已有设备能力映射，可同步候选设备；没有则由排产系统匹配 |

不写入：

- 正式 `work_order`
- 正式 `operationplan`
- ERP 领料、预占、库存流水
- 工单报工相关数据

`demand.name` 建议使用 `preplan_no`，例如 `PP202606170001`。这样可以直接复用排产系统现有 `order` 参数。

## mold-scheduling 改造点

### 订单列表

修改 `D:\mold-scheduling\freppledb\scheduling\api.py` 中 `api_order_scheduling_orders`：

- 保留正式工单来源。
- 增加 `demand.source = 'erp_preplan'` 的预排产任务。
- 对 `erp_preplan` 行展示为 `待到料` 或 `预排产任务`。
- 状态统计不能只依赖正式 `operationplan`，当没有 `operationplan` 时，用 `operation_p` 计算 `operation_count`。

返回字段建议增加：

| 字段 | 说明 |
| --- | --- |
| `order_type` | `formal_work_order` 或 `preplan_order` |
| `material_status` | `pending` |
| `source` | `erp_preplan` |
| `can_formal_schedule` | 预排产任务为 `false` |

### 零件和工序

现有 `_get_order_scheduling_demand_rows` 和 `_get_order_scheduling_operations` 可以复用。

关键要求：

- `demand.item_id` 必须能对应 `item.name`
- `operation_p.item_id` 必须等于零件号
- `operation_p.duration` 或 `duration_per` 必须有值
- `operation_p.sequence` 要能表达工序顺序

### 预排产接口

`api_preplan_preview` 可以继续使用现有契约：

```json
{
  "order": "PP202606170001",
  "scope_type": "order",
  "part": null,
  "material_status": "pending",
  "material_eta": "2026-06-20 18:00:00",
  "schedule_mode": "backward"
}
```

不建议新增一套完全独立的预排产算法入口。优先复用现有：

- `_resolve_preplan_scope_request`
- `_resolve_order_scheduling_scope`
- `_get_order_scheduling_operations`
- `_build_preplan_solver_tasks`
- `solve_schedule`

## 前端改造点

### ERP 前端

建议入口：

- 模具详情页：`下达预排产`
- 零件详情页：`下达预排产`
- 工单管理或生产计划页：新增 `预排产任务` tab

页面行为：

- 支持按模具批量选择零件。
- 展示工艺路线是否完整。
- 展示工时是否完整。
- 展示物料状态，未齐套时显示 `待到料`。
- 下达后给出跳转到预排产页面的入口。

### 排产前端

现有 `SmartSchedulingWorkspace` 可保留，但文案需要调整：

- `请选择订单` 改为 `请选择工单/预排产任务`
- `全选所有工单` 改为 `全选所有任务`
- 列表增加任务类型标签：`正式工单` / `预排产`
- 选择 `source=erp_preplan` 的任务时，默认 `material_status = pending`
- 预排产任务不展示正式排产确认动作，或点击时提示需先转正式工单

## 转正式工单

物料齐套后，ERP 仍按原正式工单规则生成 `work_order`。

转正式工单时：

1. 校验预排产任务仍有效。
2. 重新校验物料齐套。
3. 生成正式工单。
4. 正式工单同步到 `D:\mold-scheduling`。
5. 将正式工单号写回 `production_preplan_order.converted_work_order_no`。
6. 原预排产任务状态改为 `converted`。

排产结果处理策略：

- 第一阶段：正式工单生成后重新预排或正式排产，不自动套用旧预排产结果。
- 第二阶段：支持把预排产会话作为参考，在正式工单页面提示“已有预排产方案，可复用/重算”。

## 权限建议

新增权限：

| 权限 | 说明 |
| --- | --- |
| `production:preplanOrder:list` | 查看预排产任务 |
| `production:preplanOrder:add` | 下达预排产任务 |
| `production:preplanOrder:sync` | 同步排产系统 |
| `production:preplanOrder:discard` | 废弃预排产任务 |
| `production:preplanOrder:convert` | 转正式工单 |

## 验证清单

### ERP 单元/服务验证

- 未齐套零件但有工艺路线和工时，可以生成预排产任务。
- 缺工艺路线时不能生成。
- 缺工序工时时不能生成。
- 生成预排产任务不产生 `work_order`。
- 生成预排产任务不产生库存预占和领料记录。
- 已有未关闭预排产任务时，重复下达有明确提示。

### 同步验证

- 同步后 `D:\mold-scheduling` 有对应 `demand`。
- `demand.source = erp_preplan`。
- 同步后 `item` 有零件主数据。
- 同步后 `operation_p` 有工艺路线和工时。
- 同步失败时 ERP 能记录失败原因。

### 预排产验证

- 预排产页面能选择预排产任务。
- 选择预排产任务后物料状态默认 `待到料`。
- 填写预计到料时间后可以生成预排产方案。
- 甘特图能看到预排产结果。
- 预排产结果不回写 ERP 正式工单排产状态。

### 转正式验证

- 物料未齐套时不能转正式工单。
- 物料齐套后可以转正式工单。
- 正式工单能正常进入原有领料、报工和正式排产链路。
- 原预排产任务状态变为 `converted`。

## 实施阶段

### 第一阶段：最小闭环

1. 新增 ERP 预排产任务表和后端接口。
2. 新增从 ERP 到 `D:\mold-scheduling` 的预排产任务同步。
3. 修改排产系统订单列表，让 `source=erp_preplan` 可见。
4. 调整预排产页面文案和默认物料状态。
5. 完成未齐套零件预排产验证。

### 第二阶段：转正式工单

1. 增加预排产任务转正式工单接口。
2. 关联正式工单号。
3. 增加预排产结果复用或重算入口。

### 第三阶段：风险和联动

1. 工艺变更后自动标记预排产任务失效。
2. 预计到料时间变化后自动提示重算。
3. 预排产和正式排产冲突对比。
4. 增加计划员看板统计。

## 注意事项

- 不要为了预排产放开正式工单的齐套校验。
- 不要让预排产任务进入领料、报工、库存消耗链路。
- 不要把预排产任务直接写成正式 `operationplan`，否则容易和正式排产混淆。
- 预排产任务只代表计划测算需求，正式生产执行仍以 ERP 正式工单为准。
