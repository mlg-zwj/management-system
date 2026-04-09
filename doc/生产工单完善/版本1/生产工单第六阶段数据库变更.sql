-- 生产工单第六阶段数据库变更
-- 说明：
-- 1. 本脚本用于第六阶段“重排申请处理、返工完工汇总回写”
-- 2. 主要为 work_order 增加重排处理结果字段
-- 3. 建议先在测试环境执行

ALTER TABLE work_order ADD COLUMN IF NOT EXISTS reschedule_processed_time TIMESTAMP;
ALTER TABLE work_order ADD COLUMN IF NOT EXISTS reschedule_processed_note TEXT;

CREATE INDEX IF NOT EXISTS idx_work_order_reschedule_processed_time ON work_order(reschedule_processed_time);
