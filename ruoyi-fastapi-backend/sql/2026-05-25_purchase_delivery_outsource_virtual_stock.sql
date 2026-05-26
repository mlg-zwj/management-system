BEGIN;

CREATE TABLE IF NOT EXISTS purchase_delivery_plan (
    id BIGSERIAL PRIMARY KEY,
    plan_no VARCHAR(50) NOT NULL UNIQUE,
    purchase_order_id BIGINT NOT NULL,
    purchase_order_no VARCHAR(50),
    purchase_order_detail_id BIGINT NOT NULL,
    supplier_id BIGINT,
    supplier_name VARCHAR(200),
    material_id BIGINT,
    material_no VARCHAR(50),
    material_name VARCHAR(200),
    specification VARCHAR(200),
    unit VARCHAR(20),
    mold_id BIGINT,
    mold_no VARCHAR(50),
    part_id BIGINT,
    part_no VARCHAR(50),
    part_name VARCHAR(200),
    planned_quantity NUMERIC(10, 3) DEFAULT 0,
    shipped_quantity NUMERIC(10, 3) DEFAULT 0,
    received_quantity NUMERIC(10, 3) DEFAULT 0,
    confirmed_quantity NUMERIC(10, 3) DEFAULT 0,
    receive_mode VARCHAR(30) NOT NULL DEFAULT 'company_warehouse',
    receive_site_id BIGINT,
    receive_site_name VARCHAR(200),
    receive_site_type VARCHAR(30),
    receiver_partner_id BIGINT,
    receiver_partner_name VARCHAR(200),
    address_snapshot VARCHAR(500),
    contact_snapshot VARCHAR(100),
    phone_snapshot VARCHAR(50),
    status VARCHAR(40) NOT NULL DEFAULT 'pending_ship',
    source_plan_id BIGINT,
    remark TEXT,
    created_by BIGINT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_by BIGINT,
    updated_at TIMESTAMP,
    is_deleted SMALLINT DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_purchase_delivery_plan_order_detail
    ON purchase_delivery_plan (purchase_order_detail_id, is_deleted);

CREATE INDEX IF NOT EXISTS idx_purchase_delivery_plan_supplier
    ON purchase_delivery_plan (supplier_id, status, is_deleted);

CREATE INDEX IF NOT EXISTS idx_purchase_delivery_plan_receiver
    ON purchase_delivery_plan (receiver_partner_id, receive_mode, status, is_deleted);

COMMENT ON TABLE purchase_delivery_plan IS 'purchase delivery execution split plan';
COMMENT ON COLUMN purchase_delivery_plan.receive_mode IS 'company_warehouse/direct_to_outsource';
COMMENT ON COLUMN purchase_delivery_plan.address_snapshot IS 'delivery address snapshot';
COMMENT ON COLUMN purchase_delivery_plan.status IS 'pending_ship/supplier_shipped/company_received/processor_received/company_pending_confirm/company_confirmed/virtual_inbound_created/virtual_outbound_created/closed/cancelled';

CREATE TABLE IF NOT EXISTS outsource_delivery_receipt (
    id BIGSERIAL PRIMARY KEY,
    receipt_no VARCHAR(50) NOT NULL UNIQUE,
    delivery_plan_id BIGINT NOT NULL,
    purchase_order_id BIGINT NOT NULL,
    purchase_order_detail_id BIGINT NOT NULL,
    supplier_id BIGINT,
    supplier_name VARCHAR(200),
    processor_id BIGINT NOT NULL,
    processor_name VARCHAR(200),
    received_quantity NUMERIC(10, 3) DEFAULT 0,
    qualified_quantity NUMERIC(10, 3) DEFAULT 0,
    exception_quantity NUMERIC(10, 3) DEFAULT 0,
    receipt_status VARCHAR(40) DEFAULT 'processor_received',
    receipt_voucher VARCHAR(500),
    exception_remark VARCHAR(500),
    received_by BIGINT,
    received_by_name VARCHAR(100),
    received_time TIMESTAMP,
    remark TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP,
    is_deleted SMALLINT DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_outsource_delivery_receipt_plan
    ON outsource_delivery_receipt (delivery_plan_id, is_deleted);

COMMENT ON TABLE outsource_delivery_receipt IS 'outsource direct delivery receipt';

CREATE TABLE IF NOT EXISTS outsource_delivery_company_confirm (
    id BIGSERIAL PRIMARY KEY,
    confirm_no VARCHAR(50) NOT NULL UNIQUE,
    delivery_plan_id BIGINT NOT NULL,
    receipt_id BIGINT NOT NULL,
    confirmed_quantity NUMERIC(10, 3) DEFAULT 0,
    qualified_quantity NUMERIC(10, 3) DEFAULT 0,
    purchase_in_price NUMERIC(14, 4) DEFAULT 0,
    purchase_in_amount NUMERIC(14, 2) DEFAULT 0,
    outsource_out_price NUMERIC(14, 4) DEFAULT 0,
    outsource_out_amount NUMERIC(14, 2) DEFAULT 0,
    price_diff_amount NUMERIC(14, 2) DEFAULT 0,
    price_diff_reason VARCHAR(500),
    confirm_status VARCHAR(40) DEFAULT 'company_confirmed',
    virtual_inbound_flow_id BIGINT,
    virtual_outbound_flow_id BIGINT,
    confirmed_by BIGINT,
    confirmed_by_name VARCHAR(100),
    confirmed_time TIMESTAMP,
    remark TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP,
    is_deleted SMALLINT DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_outsource_company_confirm_plan
    ON outsource_delivery_company_confirm (delivery_plan_id, is_deleted);

COMMENT ON TABLE outsource_delivery_company_confirm IS 'company confirmation for outsource direct delivery';
COMMENT ON COLUMN outsource_delivery_company_confirm.purchase_in_price IS 'virtual purchase inbound unit price';
COMMENT ON COLUMN outsource_delivery_company_confirm.outsource_out_price IS 'virtual outsource outbound unit price';

CREATE TABLE IF NOT EXISTS purchase_virtual_stock_flow (
    id BIGSERIAL PRIMARY KEY,
    flow_no VARCHAR(50) NOT NULL UNIQUE,
    flow_type VARCHAR(40) NOT NULL,
    delivery_plan_id BIGINT NOT NULL,
    receipt_id BIGINT,
    company_confirm_id BIGINT,
    purchase_order_id BIGINT,
    purchase_order_detail_id BIGINT,
    outsource_order_id BIGINT,
    supplier_id BIGINT,
    supplier_name VARCHAR(200),
    processor_id BIGINT,
    processor_name VARCHAR(200),
    material_id BIGINT,
    material_no VARCHAR(50),
    material_name VARCHAR(200),
    specification VARCHAR(200),
    unit VARCHAR(20),
    quantity NUMERIC(10, 3) DEFAULT 0,
    unit_price NUMERIC(14, 4) DEFAULT 0,
    amount NUMERIC(14, 2) DEFAULT 0,
    source_flow_id BIGINT,
    status VARCHAR(40) DEFAULT 'created',
    remark TEXT,
    created_by BIGINT,
    created_by_name VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    cancelled_by BIGINT,
    cancelled_at TIMESTAMP,
    cancel_remark VARCHAR(500),
    is_deleted SMALLINT DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_purchase_virtual_stock_flow_plan
    ON purchase_virtual_stock_flow (delivery_plan_id, flow_type, is_deleted);

COMMENT ON TABLE purchase_virtual_stock_flow IS 'virtual inbound and outbound stock cost flow';
COMMENT ON COLUMN purchase_virtual_stock_flow.flow_type IS 'virtual_purchase_inbound/virtual_outsource_outbound';

COMMIT;
