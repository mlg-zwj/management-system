-- 生产工单第五阶段数据库变更
-- 说明：
-- 1. 本脚本用于第五阶段“整修恢复、返工工单、重排申请”
-- 2. 主要为 work_order 增加返工与重排申请字段
-- 3. 建议先在测试环境执行

ALTER TABLE work_order ADD COLUMN IF NOT EXISTS is_rework_order SMALLINT DEFAULT 0;
ALTER TABLE work_order ADD COLUMN IF NOT EXISTS parent_order_id BIGINT;
ALTER TABLE work_order ADD COLUMN IF NOT EXISTS parent_order_no VARCHAR(50);
ALTER TABLE work_order ADD COLUMN IF NOT EXISTS reschedule_request_status SMALLINT DEFAULT 0;
ALTER TABLE work_order ADD COLUMN IF NOT EXISTS reschedule_request_reason TEXT;
ALTER TABLE work_order ADD COLUMN IF NOT EXISTS reschedule_request_time TIMESTAMP;

UPDATE work_order
SET is_rework_order = 0
WHERE is_rework_order IS NULL;

UPDATE work_order
SET reschedule_request_status = 0
WHERE reschedule_request_status IS NULL;

CREATE INDEX IF NOT EXISTS idx_work_order_is_rework_order ON work_order(is_rework_order);
CREATE INDEX IF NOT EXISTS idx_work_order_parent_order_id ON work_order(parent_order_id);
CREATE INDEX IF NOT EXISTS idx_work_order_reschedule_request_status ON work_order(reschedule_request_status);
