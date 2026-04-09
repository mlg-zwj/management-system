-- 生产工单第七阶段数据库变更
-- 说明：
-- 1. 本脚本用于第七阶段“重排处理自动回写、返工汇总、通知闭环”
-- 2. 主要为 work_order 增加返工汇总字段
-- 3. 通知使用现有 sys_notice 表，无需新增结构

ALTER TABLE work_order ADD COLUMN IF NOT EXISTS rework_order_count INTEGER DEFAULT 0;
ALTER TABLE work_order ADD COLUMN IF NOT EXISTS rework_completed_quantity NUMERIC(10,3) DEFAULT 0;
ALTER TABLE work_order ADD COLUMN IF NOT EXISTS rework_qualified_quantity NUMERIC(10,3) DEFAULT 0;
ALTER TABLE work_order ADD COLUMN IF NOT EXISTS rework_unqualified_quantity NUMERIC(10,3) DEFAULT 0;

UPDATE work_order
SET rework_order_count = 0
WHERE rework_order_count IS NULL;

UPDATE work_order
SET rework_completed_quantity = 0
WHERE rework_completed_quantity IS NULL;

UPDATE work_order
SET rework_qualified_quantity = 0
WHERE rework_qualified_quantity IS NULL;

UPDATE work_order
SET rework_unqualified_quantity = 0
WHERE rework_unqualified_quantity IS NULL;

CREATE INDEX IF NOT EXISTS idx_work_order_parent_order_no ON work_order(parent_order_no);
