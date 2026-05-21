-- 委外批次第一阶段：批次头与批次明细

CREATE TABLE IF NOT EXISTS outsource_batch (
    id BIGSERIAL PRIMARY KEY,
    batch_no VARCHAR(50) NOT NULL UNIQUE,
    project_id BIGINT,
    project_no VARCHAR(50),
    mold_id BIGINT,
    mold_no VARCHAR(50),
    mold_name VARCHAR(200),
    outsource_scope VARCHAR(20) NOT NULL,
    supplier_id BIGINT,
    supplier_name VARCHAR(200),
    status SMALLINT DEFAULT 0,
    item_count BIGINT DEFAULT 0,
    total_quantity NUMERIC(14, 3) DEFAULT 0,
    total_amount NUMERIC(14, 2) DEFAULT 0,
    export_count BIGINT DEFAULT 0,
    last_export_time TIMESTAMP,
    remark TEXT,
    created_at TIMESTAMP DEFAULT now(),
    updated_at TIMESTAMP,
    is_deleted SMALLINT DEFAULT 0,
    created_by BIGINT,
    updated_by BIGINT
);

COMMENT ON TABLE outsource_batch IS '委外批次表';
COMMENT ON COLUMN outsource_batch.batch_no IS '批次号';
COMMENT ON COLUMN outsource_batch.outsource_scope IS '委外范围：part-零件委外 operation-工序委外';
COMMENT ON COLUMN outsource_batch.status IS '状态：0-草稿 1-已导出 2-已发外 3-已完成 4-已作废';
COMMENT ON COLUMN outsource_batch.item_count IS '明细数量';
COMMENT ON COLUMN outsource_batch.total_quantity IS '批次数量合计';
COMMENT ON COLUMN outsource_batch.total_amount IS '批次金额合计';
COMMENT ON COLUMN outsource_batch.export_count IS '导出次数';
COMMENT ON COLUMN outsource_batch.last_export_time IS '最后导出时间';
COMMENT ON COLUMN outsource_batch.is_deleted IS '软删除标记';

CREATE TABLE IF NOT EXISTS outsource_batch_item (
    id BIGSERIAL PRIMARY KEY,
    batch_id BIGINT NOT NULL,
    batch_no VARCHAR(50),
    outsource_order_id BIGINT NOT NULL,
    order_no VARCHAR(50),
    source_no VARCHAR(100),
    project_id BIGINT,
    project_no VARCHAR(50),
    mold_id BIGINT,
    mold_no VARCHAR(50),
    part_id BIGINT,
    part_no VARCHAR(50),
    part_name VARCHAR(200),
    process_id BIGINT,
    process_name VARCHAR(200),
    operation_id BIGINT,
    operation_name VARCHAR(200),
    outsource_scope VARCHAR(20) NOT NULL,
    supplier_id BIGINT,
    supplier_name VARCHAR(200),
    quantity NUMERIC(10, 2),
    unit_price NUMERIC(14, 2),
    accounting_unit_price NUMERIC(14, 2),
    accounting_heat_treatment_fee NUMERIC(14, 2),
    accounting_process VARCHAR(200),
    accounting_processing_fee NUMERIC(14, 2),
    total_amount NUMERIC(14, 2),
    sort_no BIGINT DEFAULT 0,
    remark TEXT,
    created_at TIMESTAMP DEFAULT now(),
    updated_at TIMESTAMP,
    is_deleted SMALLINT DEFAULT 0,
    created_by BIGINT,
    updated_by BIGINT
);

COMMENT ON TABLE outsource_batch_item IS '委外批次明细表';
COMMENT ON COLUMN outsource_batch_item.batch_id IS '批次ID';
COMMENT ON COLUMN outsource_batch_item.outsource_order_id IS '委外工单ID';
COMMENT ON COLUMN outsource_batch_item.outsource_scope IS '委外范围快照';
COMMENT ON COLUMN outsource_batch_item.sort_no IS '排序号';
COMMENT ON COLUMN outsource_batch_item.is_deleted IS '软删除标记';

CREATE INDEX IF NOT EXISTS idx_outsource_batch_mold_scope ON outsource_batch (mold_no, outsource_scope);
CREATE INDEX IF NOT EXISTS idx_outsource_batch_status ON outsource_batch (status);
CREATE INDEX IF NOT EXISTS idx_outsource_batch_item_batch ON outsource_batch_item (batch_id);
CREATE INDEX IF NOT EXISTS idx_outsource_batch_item_order ON outsource_batch_item (outsource_order_id);

CREATE UNIQUE INDEX IF NOT EXISTS uk_outsource_batch_item_active_order
ON outsource_batch_item (batch_id, outsource_order_id)
WHERE COALESCE(is_deleted, 0) = 0;
