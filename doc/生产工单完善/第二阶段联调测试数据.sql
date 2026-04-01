-- 第二阶段联调测试数据
-- 用途：
-- 1. 在 BOM 尚未正式接入前，先造一套最小可用测试数据
-- 2. 用于验证“生成工单 -> 待排产 -> 排产回写/排产失败”
-- 3. 数据为固定测试ID，可重复执行
--
-- 使用说明：
-- 1. 先执行第一阶段、第二阶段数据库变更脚本
-- 2. 再执行本脚本
-- 3. 执行后进入“工单管理 -> 生成工单”进行测试
--
-- 本脚本会准备：
-- 1. 2个工序
-- 2. 1条工艺
-- 3. 1个模具（material_complete = 1）
-- 4. 1个零件（绑定工艺）
--
-- 测试编号：
-- 模具：TEST-MOLD-001
-- 零件：TEST-PART-001
-- 工艺：TEST-PROCESS-001

BEGIN;

-- 清理测试工单，避免重复生成时被“未关闭工单”拦截
DELETE FROM work_order WHERE part_id = 920001;

-- 工序主数据
INSERT INTO operation (
    id, operation_no, operation_name, hours, is_outsourceable, workstation,
    equipment_code, quality_std, description, created_at, is_deleted
)
VALUES
    (900001, 'TEST-OP-001', '粗加工', 2.00, 0, 'TEST-CNC', 'TEST-EQ-001', '按测试标准', '联调测试工序-粗加工', NOW(), 0),
    (900002, 'TEST-OP-002', '精加工', 3.00, 0, 'TEST-CNC', 'TEST-EQ-002', '按测试标准', '联调测试工序-精加工', NOW(), 0)
ON CONFLICT (id) DO UPDATE SET
    operation_no = EXCLUDED.operation_no,
    operation_name = EXCLUDED.operation_name,
    hours = EXCLUDED.hours,
    is_outsourceable = EXCLUDED.is_outsourceable,
    workstation = EXCLUDED.workstation,
    equipment_code = EXCLUDED.equipment_code,
    quality_std = EXCLUDED.quality_std,
    description = EXCLUDED.description,
    updated_at = NOW(),
    is_deleted = 0;

-- 工艺主数据
INSERT INTO process (
    id, process_no, process_name, is_standard, version, total_hours, description, created_at, is_deleted
)
VALUES (
    910001, 'TEST-PROCESS-001', '测试工艺路线', 0, 'V1', 5.00, '用于第二阶段联调的测试工艺', NOW(), 0
)
ON CONFLICT (id) DO UPDATE SET
    process_no = EXCLUDED.process_no,
    process_name = EXCLUDED.process_name,
    is_standard = EXCLUDED.is_standard,
    version = EXCLUDED.version,
    total_hours = EXCLUDED.total_hours,
    description = EXCLUDED.description,
    updated_at = NOW(),
    is_deleted = 0;

-- 工艺工序关联
DELETE FROM process_operation WHERE process_id = 910001;

INSERT INTO process_operation (
    id, process_id, operation_id, sequence, hours, is_outsourceable,
    workstation, quality_std, description, created_at, is_deleted
)
VALUES
    (911001, 910001, 900001, 1, 2.00, 0, 'TEST-CNC', '按测试标准', '第一道工序', NOW(), 0),
    (911002, 910001, 900002, 2, 3.00, 0, 'TEST-CNC', '按测试标准', '第二道工序', NOW(), 0)
ON CONFLICT (id) DO UPDATE SET
    process_id = EXCLUDED.process_id,
    operation_id = EXCLUDED.operation_id,
    sequence = EXCLUDED.sequence,
    hours = EXCLUDED.hours,
    is_outsourceable = EXCLUDED.is_outsourceable,
    workstation = EXCLUDED.workstation,
    quality_std = EXCLUDED.quality_std,
    description = EXCLUDED.description,
    updated_at = NOW(),
    is_deleted = 0;

-- 模具测试数据
INSERT INTO mold (
    id, mold_no, mold_name, mold_type, quantity, material_complete, part_complete,
    material_complete_date, status, planned_start_time, planned_end_time, priority,
    description, created_at, is_deleted
)
VALUES (
    930001, 'TEST-MOLD-001', '联调测试模具', 'test', 1, 1, 0,
    NOW(), 'designing', NOW(), NOW() + INTERVAL '7 day', 5,
    '用于工单与排产协同测试', NOW(), 0
)
ON CONFLICT (id) DO UPDATE SET
    mold_no = EXCLUDED.mold_no,
    mold_name = EXCLUDED.mold_name,
    mold_type = EXCLUDED.mold_type,
    quantity = EXCLUDED.quantity,
    material_complete = 1,
    part_complete = 0,
    material_complete_date = NOW(),
    status = EXCLUDED.status,
    planned_start_time = EXCLUDED.planned_start_time,
    planned_end_time = EXCLUDED.planned_end_time,
    priority = EXCLUDED.priority,
    description = EXCLUDED.description,
    updated_at = NOW(),
    is_deleted = 0;

-- 零件测试数据
INSERT INTO part (
    id, part_no, part_name, mold_id, mold_no, process_id, process_name,
    category, material, drawing_no, drawing_version, quantity, status,
    created_at, is_deleted
)
VALUES (
    920001, 'TEST-PART-001', '联调测试零件', 930001, 'TEST-MOLD-001', '910001', '测试工艺路线',
    '测试件', 'NAK80', 'TEST-DWG-001', 'A', 1, 'pending',
    NOW(), 0
)
ON CONFLICT (id) DO UPDATE SET
    part_no = EXCLUDED.part_no,
    part_name = EXCLUDED.part_name,
    mold_id = EXCLUDED.mold_id,
    mold_no = EXCLUDED.mold_no,
    process_id = EXCLUDED.process_id,
    process_name = EXCLUDED.process_name,
    category = EXCLUDED.category,
    material = EXCLUDED.material,
    drawing_no = EXCLUDED.drawing_no,
    drawing_version = EXCLUDED.drawing_version,
    quantity = EXCLUDED.quantity,
    status = EXCLUDED.status,
    updated_at = NOW(),
    is_deleted = 0;

COMMIT;

-- 验证查询
-- 1. 候选零件条件是否成立
-- SELECT id, mold_no, material_complete FROM mold WHERE id = 930001;
-- SELECT id, part_no, process_id, process_name FROM part WHERE id = 920001;
-- SELECT process_id, operation_id, sequence, hours FROM process_operation WHERE process_id = 910001 ORDER BY sequence;
