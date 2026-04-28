-- 生产工单第二阶段数据库变更
-- 说明：
-- 1. 本脚本用于第二阶段“排产协同接口与回写”
-- 2. 不包含排产算法相关逻辑
-- 3. 建议先在测试环境执行并联调

ALTER TABLE work_order ADD COLUMN IF NOT EXISTS schedule_batch_no VARCHAR(50);
ALTER TABLE work_order ADD COLUMN IF NOT EXISTS schedule_version VARCHAR(50);
ALTER TABLE work_order ADD COLUMN IF NOT EXISTS conflict_flag SMALLINT DEFAULT 0;
ALTER TABLE work_order ADD COLUMN IF NOT EXISTS conflict_reason TEXT;
ALTER TABLE work_order ADD COLUMN IF NOT EXISTS schedule_feedback_time TIMESTAMP;

UPDATE work_order
SET conflict_flag = 0
WHERE conflict_flag IS NULL;

CREATE INDEX IF NOT EXISTS idx_work_order_schedule_batch_no ON work_order(schedule_batch_no);
CREATE INDEX IF NOT EXISTS idx_work_order_schedule_version ON work_order(schedule_version);
CREATE INDEX IF NOT EXISTS idx_work_order_conflict_flag ON work_order(conflict_flag);
