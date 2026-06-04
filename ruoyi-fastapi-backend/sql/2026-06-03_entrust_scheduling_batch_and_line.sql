-- 排产直推：接收 mold-scheduling 推送的委外数据
-- 对应文档：doc/委外协同边界-management-system委外开发.md

-- 1. 排产推送批次头
CREATE TABLE IF NOT EXISTS entrust_scheduling_batch (
    id              serial PRIMARY KEY,
    batch_no        varchar(64) NOT NULL,
    source_system   varchar(32) NOT NULL DEFAULT 'mold-scheduling',
    outsource_type  varchar(20) NOT NULL DEFAULT 'part',
    status          varchar(32) NOT NULL DEFAULT 'pending',
    total_lines     int NOT NULL DEFAULT 0,
    decided_lines   int NOT NULL DEFAULT 0,
    remark          text,
    created_at      timestamp NOT NULL DEFAULT now(),
    updated_at      timestamp NOT NULL DEFAULT now(),
    CONSTRAINT uk_entrust_scheduling_batch_no UNIQUE (batch_no)
);

COMMENT ON TABLE entrust_scheduling_batch IS '排产推送批次头';
COMMENT ON COLUMN entrust_scheduling_batch.batch_no IS '排产批次号（排产侧提供）';
COMMENT ON COLUMN entrust_scheduling_batch.source_system IS '来源系统';
COMMENT ON COLUMN entrust_scheduling_batch.outsource_type IS 'part/operation';
COMMENT ON COLUMN entrust_scheduling_batch.status IS 'pending/decided/cancelled';

-- 2. 排产推送明细行
CREATE TABLE IF NOT EXISTS entrust_scheduling_line (
    id                  serial PRIMARY KEY,
    batch_id            int NOT NULL REFERENCES entrust_scheduling_batch(id),
    callback_ref        varchar(128) NOT NULL,
    source_order_no     varchar(64),
    mold_no             varchar(64) NOT NULL,
    mold_code_norm      varchar(64),
    part_no             varchar(64) NOT NULL,
    part_name           varchar(255),
    material            varchar(100),
    length_val          numeric(14,2),
    width_val           numeric(14,2),
    height_val          numeric(14,2),
    qty                 numeric(10,2) NOT NULL,
    weight_kg           numeric(14,3),
    heat_treatment      varchar(100),
    accounting_process  varchar(200),
    outsource_scope     varchar(20),
    is_first_operation  boolean,
    outbound_source_type varchar(32),
    completed_operations jsonb,
    pending_operations  jsonb,
    outsource_operations jsonb,
    required_ship_date  date,
    required_receive_date date,
    unit_price          numeric(14,2),
    processing_fee      numeric(14,2),
    heat_treatment_fee  numeric(14,2),
    total_amount        numeric(14,2),
    decided             boolean NOT NULL DEFAULT false,
    project_id          int,
    upload_batch_id     int,
    raw_json            jsonb,
    remark              text,
    created_at          timestamp NOT NULL DEFAULT now(),
    updated_at          timestamp NOT NULL DEFAULT now(),
    CONSTRAINT uk_entrust_scheduling_line_ref UNIQUE (callback_ref)
);

COMMENT ON TABLE entrust_scheduling_line IS '排产推送明细行';
COMMENT ON COLUMN entrust_scheduling_line.callback_ref IS '排产侧主关联键（幂等去重）';
COMMENT ON COLUMN entrust_scheduling_line.is_first_operation IS '是否第一道工序（排产侧判断）';
COMMENT ON COLUMN entrust_scheduling_line.outbound_source_type IS 'material/semi_finished';
COMMENT ON COLUMN entrust_scheduling_line.raw_json IS '排产推送原始JSON';
