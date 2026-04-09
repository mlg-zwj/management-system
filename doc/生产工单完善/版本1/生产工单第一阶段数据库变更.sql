-- 生产工单第一阶段数据库变更
-- 说明：
-- 1. 本脚本只覆盖第一阶段“待排产工单池”所需字段
-- 2. BOM 模块不在本脚本内改动
-- 3. 建议在测试环境先执行验证

ALTER TABLE work_order ADD COLUMN IF NOT EXISTS process_id BIGINT;
ALTER TABLE work_order ADD COLUMN IF NOT EXISTS process_name VARCHAR(200);
ALTER TABLE work_order ADD COLUMN IF NOT EXISTS operation_sequence INTEGER;
ALTER TABLE work_order ADD COLUMN IF NOT EXISTS required_end_time TIMESTAMP;
ALTER TABLE work_order ADD COLUMN IF NOT EXISTS source_type VARCHAR(30) DEFAULT 'part_process';
ALTER TABLE work_order ADD COLUMN IF NOT EXISTS schedule_status SMALLINT DEFAULT 0;
ALTER TABLE work_order ADD COLUMN IF NOT EXISTS bom_version VARCHAR(50);

UPDATE work_order
SET schedule_status = CASE
    WHEN equipment_id IS NOT NULL THEN 1
    ELSE 0
END
WHERE schedule_status IS NULL;

CREATE INDEX IF NOT EXISTS idx_work_order_schedule_status ON work_order(schedule_status);
CREATE INDEX IF NOT EXISTS idx_work_order_process_id ON work_order(process_id);
CREATE INDEX IF NOT EXISTS idx_work_order_part_status ON work_order(part_id, status);
