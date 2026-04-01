-- 生产工单第四阶段数据库变更
-- 说明：
-- 1. 本脚本用于第四阶段“异常、返工、设变影响工单”
-- 2. 主要为 work_order 增加异常与设变影响标记字段
-- 3. 建议先在测试环境执行

ALTER TABLE work_order ADD COLUMN IF NOT EXISTS abnormal_status SMALLINT DEFAULT 0;
ALTER TABLE work_order ADD COLUMN IF NOT EXISTS repair_order_id BIGINT;
ALTER TABLE work_order ADD COLUMN IF NOT EXISTS repair_order_no VARCHAR(50);
ALTER TABLE work_order ADD COLUMN IF NOT EXISTS design_change_impact_flag SMALLINT DEFAULT 0;
ALTER TABLE work_order ADD COLUMN IF NOT EXISTS design_change_impact_note TEXT;

UPDATE work_order
SET abnormal_status = 0
WHERE abnormal_status IS NULL;

UPDATE work_order
SET design_change_impact_flag = 0
WHERE design_change_impact_flag IS NULL;

CREATE INDEX IF NOT EXISTS idx_work_order_abnormal_status ON work_order(abnormal_status);
CREATE INDEX IF NOT EXISTS idx_work_order_repair_order_id ON work_order(repair_order_id);
CREATE INDEX IF NOT EXISTS idx_work_order_design_change_impact_flag ON work_order(design_change_impact_flag);
