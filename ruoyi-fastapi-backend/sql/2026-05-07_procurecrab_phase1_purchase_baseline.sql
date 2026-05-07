BEGIN;

-- ProcureCrab 迁移阶段 1：采购域基线 SQL
-- 目标：
-- 1. 收敛 design_upload_import_service 的运行时补字段
-- 2. 收敛 purchase_supplier_delivery_service / purchase_arrival_confirm_service 的运行时补结构
-- 3. 为后续阶段按主流程顺着改提供稳定 schema 基线

-- ----------------------------
-- purchase_request：设计上传来源与变更原因字段
-- ----------------------------
ALTER TABLE purchase_request
    ADD COLUMN IF NOT EXISTS source_system VARCHAR(50),
    ADD COLUMN IF NOT EXISTS source_type VARCHAR(50),
    ADD COLUMN IF NOT EXISTS change_reason_type VARCHAR(50),
    ADD COLUMN IF NOT EXISTS change_reason_sub_type VARCHAR(50),
    ADD COLUMN IF NOT EXISTS change_reason_text VARCHAR(500),
    ADD COLUMN IF NOT EXISTS urgency_level VARCHAR(20),
    ADD COLUMN IF NOT EXISTS source_file_name VARCHAR(255);

COMMENT ON COLUMN purchase_request.source_system IS '来源系统';
COMMENT ON COLUMN purchase_request.source_type IS '来源类型';
COMMENT ON COLUMN purchase_request.change_reason_type IS '变更主类型';
COMMENT ON COLUMN purchase_request.change_reason_sub_type IS '变更子类型';
COMMENT ON COLUMN purchase_request.change_reason_text IS '变更原因说明';
COMMENT ON COLUMN purchase_request.urgency_level IS '紧急程度';
COMMENT ON COLUMN purchase_request.source_file_name IS '来源文件名';

-- ----------------------------
-- design_upload_session：设计上传临时会话表
-- ----------------------------
CREATE TABLE IF NOT EXISTS design_upload_session (
    id BIGSERIAL PRIMARY KEY,
    file_name VARCHAR(255) NOT NULL,
    sheet_type VARCHAR(50) NOT NULL,
    mold_code VARCHAR(100),
    parsed_payload_json TEXT NOT NULL,
    warnings_json TEXT,
    errors_json TEXT,
    status VARCHAR(32) NOT NULL DEFAULT 'parsed',
    created_by BIGINT,
    created_at TIMESTAMP DEFAULT now(),
    updated_at TIMESTAMP DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_design_upload_session_status ON design_upload_session (status);
CREATE INDEX IF NOT EXISTS idx_design_upload_session_created_at ON design_upload_session (created_at);

COMMENT ON TABLE design_upload_session IS '设计上传临时会话表';
COMMENT ON COLUMN design_upload_session.file_name IS '文件名';
COMMENT ON COLUMN design_upload_session.sheet_type IS '清单类型';
COMMENT ON COLUMN design_upload_session.mold_code IS '模具号';
COMMENT ON COLUMN design_upload_session.parsed_payload_json IS '解析结果JSON';
COMMENT ON COLUMN design_upload_session.warnings_json IS '告警JSON';
COMMENT ON COLUMN design_upload_session.errors_json IS '错误JSON';
COMMENT ON COLUMN design_upload_session.status IS '状态';
COMMENT ON COLUMN design_upload_session.created_by IS '创建人';
COMMENT ON COLUMN design_upload_session.created_at IS '创建时间';
COMMENT ON COLUMN design_upload_session.updated_at IS '更新时间';

-- ----------------------------
-- purchase_supplier_delivery：发货与到货衍生字段
-- ----------------------------
ALTER TABLE purchase_supplier_delivery
    ADD COLUMN IF NOT EXISTS arrival_confirmed_qty NUMERIC(10, 3) DEFAULT 0,
    ADD COLUMN IF NOT EXISTS arrival_exception_qty NUMERIC(10, 3) DEFAULT 0,
    ADD COLUMN IF NOT EXISTS return_qty NUMERIC(10, 3) DEFAULT 0,
    ADD COLUMN IF NOT EXISTS arrival_status VARCHAR(30) DEFAULT 'pending_arrival_confirm';

UPDATE purchase_supplier_delivery
SET arrival_confirmed_qty = 0
WHERE arrival_confirmed_qty IS NULL;

UPDATE purchase_supplier_delivery
SET arrival_exception_qty = 0
WHERE arrival_exception_qty IS NULL;

UPDATE purchase_supplier_delivery
SET return_qty = 0
WHERE return_qty IS NULL;

UPDATE purchase_supplier_delivery
SET arrival_status = 'pending_arrival_confirm'
WHERE arrival_status IS NULL OR btrim(arrival_status) = '';

COMMENT ON COLUMN purchase_supplier_delivery.arrival_confirmed_qty IS '到货确认数量';
COMMENT ON COLUMN purchase_supplier_delivery.arrival_exception_qty IS '到货异常数量';
COMMENT ON COLUMN purchase_supplier_delivery.return_qty IS '退回数量';
COMMENT ON COLUMN purchase_supplier_delivery.arrival_status IS '到货状态：pending_arrival_confirm/partial_arrival_confirmed/arrival_confirmed/cancelled';

ALTER TABLE purchase_supplier_delivery_detail
    ADD COLUMN IF NOT EXISTS arrival_confirmed_qty NUMERIC(10, 3) DEFAULT 0,
    ADD COLUMN IF NOT EXISTS arrival_exception_qty NUMERIC(10, 3) DEFAULT 0,
    ADD COLUMN IF NOT EXISTS return_qty NUMERIC(10, 3) DEFAULT 0;

UPDATE purchase_supplier_delivery_detail
SET arrival_confirmed_qty = 0
WHERE arrival_confirmed_qty IS NULL;

UPDATE purchase_supplier_delivery_detail
SET arrival_exception_qty = 0
WHERE arrival_exception_qty IS NULL;

UPDATE purchase_supplier_delivery_detail
SET return_qty = 0
WHERE return_qty IS NULL;

COMMENT ON COLUMN purchase_supplier_delivery_detail.arrival_confirmed_qty IS '到货确认数量';
COMMENT ON COLUMN purchase_supplier_delivery_detail.arrival_exception_qty IS '到货异常数量';
COMMENT ON COLUMN purchase_supplier_delivery_detail.return_qty IS '退回数量';

-- ----------------------------
-- purchase_supplier_delivery_exception：发货/到货异常记录
-- ----------------------------
CREATE TABLE IF NOT EXISTS purchase_supplier_delivery_exception (
    id BIGSERIAL PRIMARY KEY,
    delivery_id BIGINT NOT NULL,
    delivery_detail_id BIGINT NOT NULL,
    purchase_order_id BIGINT,
    purchase_order_no VARCHAR(50),
    purchase_order_detail_id BIGINT,
    partner_id BIGINT,
    partner_name VARCHAR(200),
    material_id BIGINT,
    material_no VARCHAR(50),
    material_name VARCHAR(200),
    exception_qty NUMERIC(10, 3) DEFAULT 0,
    exception_type VARCHAR(50),
    remark VARCHAR(500),
    process_status VARCHAR(30) DEFAULT 'created',
    process_remark VARCHAR(500),
    created_by BIGINT,
    created_at TIMESTAMP DEFAULT now(),
    updated_by BIGINT,
    updated_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_purchase_supplier_delivery_exception_delivery_id
    ON purchase_supplier_delivery_exception (delivery_id);

CREATE INDEX IF NOT EXISTS idx_purchase_supplier_delivery_exception_detail_id
    ON purchase_supplier_delivery_exception (delivery_detail_id);

COMMENT ON TABLE purchase_supplier_delivery_exception IS '供应商发货/到货异常记录表';
COMMENT ON COLUMN purchase_supplier_delivery_exception.delivery_id IS '发货单ID';
COMMENT ON COLUMN purchase_supplier_delivery_exception.delivery_detail_id IS '发货明细ID';
COMMENT ON COLUMN purchase_supplier_delivery_exception.purchase_order_id IS '采购订单ID';
COMMENT ON COLUMN purchase_supplier_delivery_exception.purchase_order_no IS '采购订单号';
COMMENT ON COLUMN purchase_supplier_delivery_exception.purchase_order_detail_id IS '采购订单明细ID';
COMMENT ON COLUMN purchase_supplier_delivery_exception.partner_id IS '供应商ID';
COMMENT ON COLUMN purchase_supplier_delivery_exception.partner_name IS '供应商名称';
COMMENT ON COLUMN purchase_supplier_delivery_exception.material_id IS '物料ID';
COMMENT ON COLUMN purchase_supplier_delivery_exception.material_no IS '物料编号';
COMMENT ON COLUMN purchase_supplier_delivery_exception.material_name IS '物料名称';
COMMENT ON COLUMN purchase_supplier_delivery_exception.exception_qty IS '异常数量';
COMMENT ON COLUMN purchase_supplier_delivery_exception.exception_type IS '异常类型';
COMMENT ON COLUMN purchase_supplier_delivery_exception.remark IS '异常备注';
COMMENT ON COLUMN purchase_supplier_delivery_exception.process_status IS '处理状态：created/processing/closed';
COMMENT ON COLUMN purchase_supplier_delivery_exception.process_remark IS '处理说明';

-- ----------------------------
-- purchase_supplier_arrival_confirm：到货确认主表/明细表
-- ----------------------------
CREATE TABLE IF NOT EXISTS purchase_supplier_arrival_confirm (
    id BIGSERIAL PRIMARY KEY,
    arrival_confirm_no VARCHAR(50) NOT NULL UNIQUE,
    delivery_id BIGINT NOT NULL,
    delivery_no VARCHAR(50),
    arrival_status VARCHAR(30) DEFAULT 'pending_arrival_confirm',
    confirmed_by BIGINT,
    confirmed_at TIMESTAMP,
    remark VARCHAR(500),
    created_at TIMESTAMP DEFAULT now(),
    updated_at TIMESTAMP DEFAULT now(),
    is_deleted SMALLINT DEFAULT 0
);

CREATE TABLE IF NOT EXISTS purchase_supplier_arrival_confirm_detail (
    id BIGSERIAL PRIMARY KEY,
    arrival_confirm_id BIGINT NOT NULL,
    delivery_detail_id BIGINT NOT NULL,
    shipped_qty NUMERIC(10, 3) DEFAULT 0,
    confirmed_arrival_qty NUMERIC(10, 3) DEFAULT 0,
    missing_qty NUMERIC(10, 3) DEFAULT 0,
    damaged_qty NUMERIC(10, 3) DEFAULT 0,
    exception_flag SMALLINT DEFAULT 0,
    remark VARCHAR(500),
    created_at TIMESTAMP DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_purchase_supplier_arrival_confirm_delivery_id
    ON purchase_supplier_arrival_confirm (delivery_id, is_deleted);

CREATE INDEX IF NOT EXISTS idx_purchase_supplier_arrival_confirm_detail_delivery_detail_id
    ON purchase_supplier_arrival_confirm_detail (delivery_detail_id);

COMMENT ON TABLE purchase_supplier_arrival_confirm IS '供应商到货确认主表';
COMMENT ON TABLE purchase_supplier_arrival_confirm_detail IS '供应商到货确认明细表';
COMMENT ON COLUMN purchase_supplier_arrival_confirm.arrival_confirm_no IS '到货确认单号';
COMMENT ON COLUMN purchase_supplier_arrival_confirm.delivery_id IS '发货单ID';
COMMENT ON COLUMN purchase_supplier_arrival_confirm.delivery_no IS '发货单号';
COMMENT ON COLUMN purchase_supplier_arrival_confirm.arrival_status IS '到货状态：pending_arrival_confirm/partial_arrival_confirmed/arrival_confirmed/cancelled';
COMMENT ON COLUMN purchase_supplier_arrival_confirm.confirmed_by IS '确认人';
COMMENT ON COLUMN purchase_supplier_arrival_confirm.confirmed_at IS '确认时间';
COMMENT ON COLUMN purchase_supplier_arrival_confirm.remark IS '备注';
COMMENT ON COLUMN purchase_supplier_arrival_confirm_detail.arrival_confirm_id IS '到货确认ID';
COMMENT ON COLUMN purchase_supplier_arrival_confirm_detail.delivery_detail_id IS '发货明细ID';
COMMENT ON COLUMN purchase_supplier_arrival_confirm_detail.shipped_qty IS '发货数量';
COMMENT ON COLUMN purchase_supplier_arrival_confirm_detail.confirmed_arrival_qty IS '确认到货数量';
COMMENT ON COLUMN purchase_supplier_arrival_confirm_detail.missing_qty IS '缺失数量';
COMMENT ON COLUMN purchase_supplier_arrival_confirm_detail.damaged_qty IS '破损数量';
COMMENT ON COLUMN purchase_supplier_arrival_confirm_detail.exception_flag IS '异常标记';
COMMENT ON COLUMN purchase_supplier_arrival_confirm_detail.remark IS '备注';

COMMIT;
