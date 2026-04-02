# 全流程测试步骤与预期验收结果

这份文档配合 `ruoyi-fastapi-backend/sql/full_process_test_seed.sql` 使用。

说明：

1. 这里写的是“预期验收结果”，不是我已经在你的业务环境里实际跑出来的结果。
2. 你测试时如果和下面的预期不一致，就可以直接记为缺陷。
3. 本次样例统一使用 `UT-202604` 前缀。

## 一、测试主对象

| 类型 | 编号 | 用途 |
|------|------|------|
| 合同 | `HT-UT-202604-001` | 项目入口 |
| 项目 | `PRJ-UT-202604-001` | 总测试项目 |
| 模具A | `M-UT-202604-01` | 正常主线：缺料 -> 采购 -> 交付 |
| 模具B | `M-UT-202604-02` | 异常主线：试模失败 -> 整修 -> 二次试模 |

## 二、导入与基线检查

先执行：

```sql
\i 'd:/management-system/ruoyi-fastapi-backend/sql/full_process_test_seed.sql'
```

基线检查 SQL：

```sql
select contract_no, contract_name, status
from contract
where contract_no = 'HT-UT-202604-001';

select project_no, project_name, status
from project
where project_no = 'PRJ-UT-202604-001';

select mold_no, mold_name, material_complete, part_complete, status
from mold
where mold_no in ('M-UT-202604-01', 'M-UT-202604-02')
order by mold_no;

select m.mold_no, b.bom_no, b.material_name, b.quantity, b.stock_quantity, b.shortage_quantity
from bom b
join mold m on m.id = b.mold_id
where m.mold_no in ('M-UT-202604-01', 'M-UT-202604-02')
order by m.mold_no, b.bom_no;
```

基线预期：

1. 合同、项目、两套模具都能查到。
2. `M-UT-202604-01` 的 `material_complete = 0`。
3. `M-UT-202604-02` 的 `material_complete = 1`。
4. `M-UT-202604-01` 存在 2 条缺料：
导柱D20 缺 2，纯铜电极料缺 2。

## 三、主线A：缺料采购到交付

### 1. 查看 BOM 和齐套状态

菜单建议：

1. 项目管理 -> 模具列表 -> 打开 `M-UT-202604-01`
2. 查看零件列表、BOM、齐套状态

预期结果：

1. 模具A下有 2 个零件。
2. BOM 共 4 条。
3. 模具状态为未齐套。

核对 SQL：

```sql
select b.bom_no, b.material_name, b.shortage_quantity
from bom b
where b.mold_id = (select id from mold where mold_no = 'M-UT-202604-01')
order by b.bom_no;
```

### 2. 创建采购申请

操作：

1. 采购管理 -> 采购申请
2. 基于 `M-UT-202604-01` 的缺料创建采购申请
3. 明细至少包含：
导柱D20 2个、纯铜电极料 2KG

预期结果：

1. 生成 1 张采购申请单。
2. 申请状态为待审批。
3. 申请明细关联到正确的模具、零件、BOM。

核对 SQL：

```sql
select request_no, title, status
from purchase_request
where title like '%M-UT-202604-01%'
order by id desc
limit 1;

select request_no, material_name, quantity, mold_no, part_name, status
from purchase_request_detail
where request_id = (
  select id
  from purchase_request
  where title like '%M-UT-202604-01%'
  order by id desc
  limit 1
)
order by id;
```

### 3. 审批并下采购订单

操作：

1. 审批采购申请
2. 基于申请生成采购订单
3. 确认采购订单

预期结果：

1. 采购订单明细 2 条。
2. 采购订单状态由“待确认”变为“已确认”。
3. 明细带出 BOM、模具、零件信息。

核对 SQL：

```sql
select order_no, request_no, partner_name, status
from purchase_order
where request_no = (
  select request_no
  from purchase_request
  where title like '%M-UT-202604-01%'
  order by id desc
  limit 1
)
order by id desc
limit 1;

select order_no, material_name, quantity, inbound_quantity, mold_no, part_name, status
from purchase_order_detail
where order_id = (
  select id
  from purchase_order
  where request_no = (
    select request_no
    from purchase_request
    where title like '%M-UT-202604-01%'
    order by id desc
    limit 1
  )
  order by id desc
  limit 1
)
order by id;
```

### 4. 到货入库并验证齐套

操作：

1. 仓储管理 -> 入库单
2. 基于采购订单创建入库单
3. 入库：
导柱D20 2个，纯铜电极料 2KG
4. 检验结果选择合格并确认入库

预期结果：

1. 入库单状态为已入库。
2. BOM 缺料回写为 0。
3. `M-UT-202604-01` 的 `material_complete = 1`。
4. 物料库存至少变为：
导柱D20 = 4，纯铜电极料 = 5。

核对 SQL：

```sql
select material_name, stock_quantity
from material
where material_no in ('MAT-UT-D20', 'MAT-UT-CU')
order by material_no;

select b.bom_no, b.material_name, b.shortage_quantity
from bom b
where b.mold_id = (select id from mold where mold_no = 'M-UT-202604-01')
order by b.bom_no;

select mold_no, material_complete, material_complete_date
from mold
where mold_no = 'M-UT-202604-01';
```

### 5. 排产并生成工单

操作：

1. 生产管理 -> 排产调度
2. 对 `M-UT-202604-01` 排产
3. 确认后生成工单

预期结果：

1. 生成 1 张排产单。
2. 生成 4 条排产明细：
2 个零件 × 2 道工序。
3. 生成 4 张工单。

核对 SQL：

```sql
select mold_no, part_no, operation_name, equipment_name, status
from production_schedule_detail
where mold_no = 'M-UT-202604-01'
order by part_no, operation_name;

select order_no, mold_no, part_no, operation_name, status
from work_order
where mold_no = 'M-UT-202604-01'
order by part_no, operation_sequence, id;
```

### 6. 工单执行、组装、试模成功、交付

操作：

1. 完成模具A的 4 张工单
2. 创建并完成组装单
3. 创建试模记录并录入成功结果
4. 创建交付单并完成签收

预期结果：

1. 4 张工单都为已完成。
2. 2 个零件都为 `completed`。
3. 模具A `part_complete = 1`。
4. 组装单状态完成，模具 `assembly_status = 2`。
5. 模具A `trial_status = 2`。
6. 交付单状态为 `received` 或等价已签收。
7. 模具A 状态为 `completed`。
8. 因为模具B 还未收口，此时项目通常仍为“进行中”。

核对 SQL：

```sql
select order_no, part_no, operation_name, status, completed_quantity, qualified_quantity
from work_order
where mold_no = 'M-UT-202604-01'
order by part_no, operation_sequence, id;

select part_no, status, completed_quantity
from part
where mold_id = (select id from mold where mold_no = 'M-UT-202604-01')
order by part_no;

select assembly_no, mold_no, status, actual_end_time
from assembly
where mold_no = 'M-UT-202604-01'
order by id desc
limit 1;

select trial_no, mold_no, status, trial_date, trial_result
from trial_mold
where mold_no = 'M-UT-202604-01'
order by id desc
limit 1;

select delivery_no, mold_no, status, acceptance_result, receive_time
from delivery
where mold_no = 'M-UT-202604-01'
order by id desc
limit 1;
```

## 四、主线B：试模失败到整修闭环

### 1. 直接排产并生成工单

因为 `M-UT-202604-02` 已齐套，可以直接排产。

操作：

1. 生产管理 -> 排产调度
2. 对 `M-UT-202604-02` 排产
3. 生成工单

预期结果：

1. 能直接进入待排产清单。
2. 生成 4 张工单：
2 个零件 × 2 道工序。

核对 SQL：

```sql
select mold_no, material_complete, part_complete, status
from mold
where mold_no = 'M-UT-202604-02';

select order_no, part_no, operation_name, status
from work_order
where mold_no = 'M-UT-202604-02'
order by part_no, operation_sequence, id;
```

### 2. 完成工单与组装

操作：

1. 完成模具B全部工单
2. 创建并完成组装单

预期结果：

1. 模具B `part_complete = 1`。
2. 能正常进入试模。

### 3. 第一次试模失败

操作：

1. 为 `M-UT-202604-02` 新增试模记录
2. 结果填写失败
3. 缺陷描述建议：
滑块干涉，需局部放电修整

预期结果：

1. 试模记录保存成功。
2. 模具B `trial_status = 3`。
3. 模具保留失败原因。

核对 SQL：

```sql
select trial_no, mold_no, status, defect_description, improvement_suggestion, trial_result
from trial_mold
where mold_no = 'M-UT-202604-02'
order by id desc
limit 1;

select mold_no, trial_status, trial_count, trial_result
from mold
where mold_no = 'M-UT-202604-02';
```

### 4. 创建整修单并完成闭环

操作：

1. 整修单管理 -> 新增整修单
2. 关联项目 `PRJ-UT-202604-001`
3. 关联模具 `M-UT-202604-02`
4. 异常环节选择“试模异常”
5. 后续补方案、进度、验收

预期结果：

1. 整修单创建成功。
2. 方案、进度、验收都有记录。
3. 整修单最终状态为“已完成”。

核对 SQL：

```sql
select repair_no, mold_id, abnormal_stage, status, current_node
from repair_order
where mold_id = (select id from mold where mold_no = 'M-UT-202604-02')
order by id desc
limit 1;

select repair_order_id, plan_title, review_status, is_current
from repair_order_plan
where repair_order_id = (
  select id
  from repair_order
  where mold_id = (select id from mold where mold_no = 'M-UT-202604-02')
  order by id desc
  limit 1
);

select repair_order_id, progress_stage, progress_percent, action_desc
from repair_order_progress
where repair_order_id = (
  select id
  from repair_order
  where mold_id = (select id from mold where mold_no = 'M-UT-202604-02')
  order by id desc
  limit 1
);

select repair_order_id, acceptance_result, acceptance_comment
from repair_order_acceptance
where repair_order_id = (
  select id
  from repair_order
  where mold_id = (select id from mold where mold_no = 'M-UT-202604-02')
  order by id desc
  limit 1
);
```

### 5. 第二次试模成功并交付

操作：

1. 为模具B再次录入试模成功
2. 创建交付单并签收

预期结果：

1. 模具B 最终状态为 `completed`。
2. 两套模具都完成后，项目 `PRJ-UT-202604-001` 应进入完成状态。

核对 SQL：

```sql
select mold_no, status, trial_status, assembly_status
from mold
where mold_no = 'M-UT-202604-02';

select project_no, status, actual_end_date
from project
where project_no = 'PRJ-UT-202604-001';
```

## 五、设变链路专项验证

建议在模具B完成排产后、最终交付前做。

### 1. 新建设变单

操作：

1. 设变管理 -> 新建设变
2. 关联项目 `PRJ-UT-202604-001`
3. 关联模具 `M-UT-202604-02`
4. 关联零件 `PART-UT-202604-03`
5. 设变内容建议：
滑块A 倒扣面放电余量从 `0.20mm` 改为 `0.35mm`

预期结果：

1. 设变单可走完：
草稿 -> 待评审 -> 待确认 -> 执行中 -> 已完成。
2. 至少生成 1 条设变明细。

核对 SQL：

```sql
select change_no, change_name, mold_no, part_no, status, estimated_cost, estimated_days
from design_change
where mold_no = 'M-UT-202604-02'
order by id desc
limit 1;

select item_no, part_no, before_content, after_content, status
from design_change_item
where change_id = (
  select id
  from design_change
  where mold_no = 'M-UT-202604-02'
  order by id desc
  limit 1
)
order by id;
```

### 2. 影响回写验证

这是第二阶段最重要的验收点。

预期结果：

1. 受影响的排产明细有影响标记。
2. 受影响的工单有影响标记。
3. 如果此时试模、交付记录已经存在，也应看到影响标记或备注。

核对 SQL：

```sql
select mold_no, part_no, operation_name, design_change_impact_flag, design_change_impact_note
from production_schedule_detail
where mold_no = 'M-UT-202604-02'
order by id;

select order_no, part_no, operation_name, design_change_impact_flag, design_change_impact_note
from work_order
where mold_no = 'M-UT-202604-02'
order by id;

select trial_no, mold_no, design_change_impact_flag, design_change_impact_note
from trial_mold
where mold_no = 'M-UT-202604-02'
order by id desc;

select delivery_no, mold_no, design_change_impact_flag, design_change_impact_note
from delivery
where mold_no = 'M-UT-202604-02'
order by id desc;
```

## 六、建议验收表

| 模块 | 测试点 | 通过标准 |
|------|--------|----------|
| 合同/项目/模具 | 基础数据可见 | 能查到合同、项目、两套模具 |
| BOM/齐套 | 缺料识别正确 | 模具A缺料2条，模具B已齐套 |
| 采购申请 | 自动带出缺料 | 明细对应 BOM/模具/零件 |
| 采购订单 | 明细关联正确 | 2条订单明细，状态流转正确 |
| 入库 | 缺料回写归零 | BOM shortage 归零，模具A齐套 |
| 排产 | 生成排产明细 | 每套模具各 4 条明细 |
| 工单 | 生成工单 | 每套模具各 4 张工单 |
| 工单回写 | 零件/模具回写 | part_complete 正确回写 |
| 组装 | 组装完工 | assembly_status = 2 |
| 试模成功链路 | 成功后可交付 | 模具A trial_status = 2 |
| 试模失败链路 | 可转整修 | 模具B trial_status = 3 后可建整修单 |
| 整修闭环 | 方案/进度/验收完整 | repair_order 最终完成 |
| 设变 | 设变单完整 | design_change 和 item 均存在 |
| 设变回写 | 影响标记存在 | schedule/work_order 有 impact flag |
| 交付 | 签收成功 | delivery status = received |
| 项目收口 | 全部模具完成后项目完成 | project.status 变完成 |

## 七、补充建议

1. 测试前先备份数据库。
2. 如果系统某一步没有“一键生成”按钮，可以改为手工新建，但对象仍然要关联到这套 `UT-202604` 数据。
3. 如果你希望，我下一步可以继续给你补一份“测试过程中每一步对应的标准查询 SQL 清单”，做成更适合边测边复制执行的版本。
