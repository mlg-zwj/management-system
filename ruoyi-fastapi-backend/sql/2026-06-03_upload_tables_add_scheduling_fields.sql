-- 排产直推：直接使用 upload 表接收排产数据
-- 清空旧数据 + 增加排产推送所需的字段

-- Step 1: 清空旧数据（先 lines 再 batches，因为有 FK）
TRUNCATE entrust_upload_lines CASCADE;
TRUNCATE entrust_upload_batches CASCADE;

-- Step 2: entrust_upload_batches 增加来源系统字段
ALTER TABLE entrust_upload_batches
    ADD COLUMN IF NOT EXISTS source_system varchar(32) DEFAULT NULL;
COMMENT ON COLUMN entrust_upload_batches.source_system IS '来源系统（mold-scheduling / excel_upload）';

-- Step 3: entrust_upload_lines 增加排产推送字段
ALTER TABLE entrust_upload_lines
    ADD COLUMN IF NOT EXISTS callback_ref varchar(128) DEFAULT NULL;
ALTER TABLE entrust_upload_lines
    ADD COLUMN IF NOT EXISTS is_first_operation boolean DEFAULT NULL;
ALTER TABLE entrust_upload_lines
    ADD COLUMN IF NOT EXISTS outbound_source_type varchar(32) DEFAULT NULL;
ALTER TABLE entrust_upload_lines
    ADD COLUMN IF NOT EXISTS completed_operations jsonb DEFAULT NULL;
ALTER TABLE entrust_upload_lines
    ADD COLUMN IF NOT EXISTS pending_operations jsonb DEFAULT NULL;
ALTER TABLE entrust_upload_lines
    ADD COLUMN IF NOT EXISTS outsource_operations jsonb DEFAULT NULL;

COMMENT ON COLUMN entrust_upload_lines.callback_ref IS '排产侧主关联键（幂等去重）';
COMMENT ON COLUMN entrust_upload_lines.is_first_operation IS '是否第一道工序';
COMMENT ON COLUMN entrust_upload_lines.outbound_source_type IS 'material / semi_finished';
COMMENT ON COLUMN entrust_upload_lines.completed_operations IS '已完成工序（JSON数组）';
COMMENT ON COLUMN entrust_upload_lines.pending_operations IS '待加工工序（JSON数组）';
COMMENT ON COLUMN entrust_upload_lines.outsource_operations IS '委外工序（JSON数组）';

-- callback_ref 唯一索引（仅非 NULL 行），用于幂等去重
CREATE UNIQUE INDEX IF NOT EXISTS uk_entrust_upload_line_callback_ref
    ON entrust_upload_lines (callback_ref) WHERE callback_ref IS NOT NULL;

-- Step 4: 旧的 scheduling 表可以后续 DROP（不影响功能）
-- DROP TABLE IF EXISTS entrust_scheduling_line;
-- DROP TABLE IF EXISTS entrust_scheduling_batch;
