-- Runtime tables and columns for semi-finished outsource inventory execution.
-- PostgreSQL script. Safe to run repeatedly.

BEGIN;

ALTER TABLE warehouse
    ADD COLUMN IF NOT EXISTS warehouse_kind varchar(20) NOT NULL DEFAULT 'physical',
    ADD COLUMN IF NOT EXISTS business_scope varchar(30) NOT NULL DEFAULT 'general',
    ADD COLUMN IF NOT EXISTS default_inventory_type varchar(30),
    ADD COLUMN IF NOT EXISTS location_enabled smallint NOT NULL DEFAULT 1,
    ADD COLUMN IF NOT EXISTS is_system smallint NOT NULL DEFAULT 0;

ALTER TABLE part_inventory
    ADD COLUMN IF NOT EXISTS inventory_status varchar(30) NOT NULL DEFAULT 'locked',
    ADD COLUMN IF NOT EXISTS quality_status varchar(30) NOT NULL DEFAULT 'pending_quality',
    ADD COLUMN IF NOT EXISTS pending_operation_json jsonb,
    ADD COLUMN IF NOT EXISTS outsource_operation_json jsonb,
    ADD COLUMN IF NOT EXISTS next_operation_id varchar(50),
    ADD COLUMN IF NOT EXISTS next_operation_name varchar(200),
    ADD COLUMN IF NOT EXISTS next_operation_mode varchar(30),
    ADD COLUMN IF NOT EXISTS source_system varchar(50),
    ADD COLUMN IF NOT EXISTS source_order_id bigint,
    ADD COLUMN IF NOT EXISTS source_order_no varchar(100),
    ADD COLUMN IF NOT EXISTS callback_ref varchar(150),
    ADD COLUMN IF NOT EXISTS batch_no varchar(100),
    ADD COLUMN IF NOT EXISTS source_inventory_type varchar(30),
    ADD COLUMN IF NOT EXISTS source_inventory_id bigint,
    ADD COLUMN IF NOT EXISTS source_inventory_no varchar(100),
    ADD COLUMN IF NOT EXISTS source_operation_id varchar(50),
    ADD COLUMN IF NOT EXISTS source_operation_name varchar(200),
    ADD COLUMN IF NOT EXISTS target_operation_id varchar(50),
    ADD COLUMN IF NOT EXISTS target_operation_name varchar(200),
    ADD COLUMN IF NOT EXISTS location_id bigint,
    ADD COLUMN IF NOT EXISTS location_no varchar(100),
    ADD COLUMN IF NOT EXISTS location_name varchar(200);

CREATE TABLE IF NOT EXISTS part_inventory_flow (
    id bigserial PRIMARY KEY,
    flow_no varchar(100) NOT NULL UNIQUE,
    flow_type varchar(30) NOT NULL,
    business_type varchar(50) NOT NULL,
    source_event_key varchar(200),
    callback_ref varchar(150),
    inventory_type varchar(30),
    inventory_id bigint,
    inventory_no varchar(100),
    source_inventory_type varchar(30),
    source_inventory_id bigint,
    source_inventory_no varchar(100),
    target_inventory_type varchar(30),
    target_inventory_id bigint,
    target_inventory_no varchar(100),
    source_warehouse_id bigint,
    source_warehouse_no varchar(50),
    source_warehouse_name varchar(100),
    target_warehouse_id bigint,
    target_warehouse_no varchar(50),
    target_warehouse_name varchar(100),
    mold_id bigint,
    mold_no varchar(100),
    part_id bigint,
    part_no varchar(100),
    part_name varchar(200),
    quantity numeric(18, 3) NOT NULL DEFAULT 0,
    before_quantity numeric(18, 3),
    after_quantity numeric(18, 3),
    source_system varchar(50),
    source_order_id bigint,
    source_order_no varchar(100),
    source_operation_id varchar(50),
    source_operation_name varchar(200),
    target_operation_id varchar(50),
    target_operation_name varchar(200),
    operation_snapshot_json jsonb,
    callback_path varchar(300),
    callback_payload_json jsonb,
    callback_status varchar(30),
    callback_error text,
    callback_attempts bigint NOT NULL DEFAULT 0,
    last_callback_at timestamp without time zone,
    remark text,
    created_by bigint,
    created_at timestamp without time zone DEFAULT now()
);

ALTER TABLE part_inventory_flow
    ADD COLUMN IF NOT EXISTS callback_path varchar(300),
    ADD COLUMN IF NOT EXISTS callback_payload_json jsonb,
    ADD COLUMN IF NOT EXISTS callback_status varchar(30),
    ADD COLUMN IF NOT EXISTS callback_error text,
    ADD COLUMN IF NOT EXISTS callback_attempts bigint NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS last_callback_at timestamp without time zone;

CREATE UNIQUE INDEX IF NOT EXISTS uk_part_inventory_flow_source_event_key
    ON part_inventory_flow (source_event_key)
    WHERE source_event_key IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_part_inventory_flow_callback_ref
    ON part_inventory_flow (callback_ref);

ALTER TABLE part_inventory_flow
    DROP CONSTRAINT IF EXISTS ck_part_inventory_flow_business_type,
    ADD CONSTRAINT ck_part_inventory_flow_business_type
        CHECK (business_type IN (
            'virtual_to_semi_finished',
            'outsource_outbound',
            'material_outbound',
            'supplier_direct_outbound',
            'outsource_inbound',
            'finished_inbound',
            'semi_finished_to_production',
            'manual_adjust'
        ));

CREATE TABLE IF NOT EXISTS part_inventory_outbound (
    id bigserial PRIMARY KEY,
    outbound_no varchar(100) NOT NULL UNIQUE,
    outbound_type varchar(30) NOT NULL DEFAULT 'outsource',
    status varchar(30) NOT NULL DEFAULT 'draft',
    supplier_id bigint,
    supplier_name varchar(200),
    outbound_time timestamp without time zone,
    callback_status varchar(30),
    callback_error text,
    remark text,
    created_by bigint,
    created_at timestamp without time zone DEFAULT now(),
    confirmed_by bigint,
    confirmed_at timestamp without time zone
);

CREATE TABLE IF NOT EXISTS part_inventory_outbound_item (
    id bigserial PRIMARY KEY,
    outbound_id bigint NOT NULL REFERENCES part_inventory_outbound(id) ON DELETE CASCADE,
    inventory_id bigint NOT NULL,
    inventory_no varchar(100),
    mold_no varchar(100),
    part_no varchar(100),
    part_name varchar(200),
    quantity numeric(18, 3) NOT NULL DEFAULT 0,
    callback_ref varchar(150),
    source_order_no varchar(100),
    operation_snapshot_json jsonb
);

-- Temporary/WIP stock keeps using virtual_location and virtual_inventory.
-- All stock movement history for this collaboration is written to part_inventory_flow,
-- so the old virtual_flow table is archived below and no longer used as the flow fact source.
CREATE TABLE IF NOT EXISTS virtual_location (
    id bigserial PRIMARY KEY,
    location_no varchar(100) UNIQUE,
    location_name varchar(200),
    warehouse_id bigint,
    warehouse_no varchar(50),
    warehouse_name varchar(100),
    operation_id varchar(50),
    operation_no varchar(50),
    operation_name varchar(200),
    equipment_id bigint,
    equipment_code varchar(100),
    equipment_name varchar(200),
    status varchar(30) NOT NULL DEFAULT 'enabled',
    remark text,
    created_at timestamp without time zone DEFAULT now(),
    updated_at timestamp without time zone
);

ALTER TABLE virtual_location
    ADD COLUMN IF NOT EXISTS location_no varchar(100),
    ADD COLUMN IF NOT EXISTS location_name varchar(200),
    ADD COLUMN IF NOT EXISTS warehouse_id bigint,
    ADD COLUMN IF NOT EXISTS warehouse_no varchar(50),
    ADD COLUMN IF NOT EXISTS warehouse_name varchar(100),
    ADD COLUMN IF NOT EXISTS operation_id varchar(50),
    ADD COLUMN IF NOT EXISTS operation_no varchar(50),
    ADD COLUMN IF NOT EXISTS operation_name varchar(200),
    ADD COLUMN IF NOT EXISTS equipment_id bigint,
    ADD COLUMN IF NOT EXISTS equipment_code varchar(100),
    ADD COLUMN IF NOT EXISTS equipment_name varchar(200),
    ADD COLUMN IF NOT EXISTS status varchar(30) NOT NULL DEFAULT 'enabled',
    ADD COLUMN IF NOT EXISTS remark text,
    ADD COLUMN IF NOT EXISTS created_at timestamp without time zone DEFAULT now(),
    ADD COLUMN IF NOT EXISTS updated_at timestamp without time zone;

CREATE TABLE IF NOT EXISTS virtual_inventory (
    id bigserial PRIMARY KEY,
    inventory_no varchar(100) UNIQUE,
    location_id bigint,
    location_no varchar(100),
    location_name varchar(200),
    source_inventory_id bigint,
    source_inventory_no varchar(100),
    work_order_id bigint,
    work_order_no varchar(100),
    quantity numeric(18, 3) NOT NULL DEFAULT 0,
    original_quantity numeric(18, 3) NOT NULL DEFAULT 0,
    available_quantity numeric(18, 3) NOT NULL DEFAULT 0,
    mold_id bigint,
    mold_no varchar(100),
    part_id bigint,
    part_no varchar(100),
    part_name varchar(200),
    operation_id varchar(50),
    operation_no varchar(50),
    operation_name varchar(200),
    equipment_id bigint,
    equipment_code varchar(100),
    equipment_name varchar(200),
    batch_no varchar(100),
    callback_ref varchar(150),
    source_system varchar(50),
    biz_event_id varchar(150),
    source_operation_id varchar(50),
    source_operation_name varchar(200),
    target_operation_id varchar(50),
    target_operation_name varchar(200),
    operation_snapshot_json jsonb,
    inbound_time timestamp without time zone,
    last_outbound_time timestamp without time zone,
    status varchar(30) NOT NULL DEFAULT 'available',
    remark text,
    created_at timestamp without time zone DEFAULT now()
);

ALTER TABLE virtual_inventory
    ADD COLUMN IF NOT EXISTS inventory_no varchar(100),
    ADD COLUMN IF NOT EXISTS location_id bigint,
    ADD COLUMN IF NOT EXISTS location_no varchar(100),
    ADD COLUMN IF NOT EXISTS location_name varchar(200),
    ADD COLUMN IF NOT EXISTS source_inventory_id bigint,
    ADD COLUMN IF NOT EXISTS source_inventory_no varchar(100),
    ADD COLUMN IF NOT EXISTS work_order_id bigint,
    ADD COLUMN IF NOT EXISTS work_order_no varchar(100),
    ADD COLUMN IF NOT EXISTS quantity numeric(18, 3) NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS original_quantity numeric(18, 3) NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS available_quantity numeric(18, 3) NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS mold_id bigint,
    ADD COLUMN IF NOT EXISTS mold_no varchar(100),
    ADD COLUMN IF NOT EXISTS part_id bigint,
    ADD COLUMN IF NOT EXISTS part_no varchar(100),
    ADD COLUMN IF NOT EXISTS part_name varchar(200),
    ADD COLUMN IF NOT EXISTS operation_id varchar(50),
    ADD COLUMN IF NOT EXISTS operation_no varchar(50),
    ADD COLUMN IF NOT EXISTS operation_name varchar(200),
    ADD COLUMN IF NOT EXISTS equipment_id bigint,
    ADD COLUMN IF NOT EXISTS equipment_code varchar(100),
    ADD COLUMN IF NOT EXISTS equipment_name varchar(200),
    ADD COLUMN IF NOT EXISTS batch_no varchar(100),
    ADD COLUMN IF NOT EXISTS callback_ref varchar(150),
    ADD COLUMN IF NOT EXISTS source_system varchar(50),
    ADD COLUMN IF NOT EXISTS biz_event_id varchar(150),
    ADD COLUMN IF NOT EXISTS source_operation_id varchar(50),
    ADD COLUMN IF NOT EXISTS source_operation_name varchar(200),
    ADD COLUMN IF NOT EXISTS target_operation_id varchar(50),
    ADD COLUMN IF NOT EXISTS target_operation_name varchar(200),
    ADD COLUMN IF NOT EXISTS operation_snapshot_json jsonb,
    ADD COLUMN IF NOT EXISTS inbound_time timestamp without time zone,
    ADD COLUMN IF NOT EXISTS last_outbound_time timestamp without time zone,
    ADD COLUMN IF NOT EXISTS status varchar(30) NOT NULL DEFAULT 'available',
    ADD COLUMN IF NOT EXISTS remark text,
    ADD COLUMN IF NOT EXISTS created_at timestamp without time zone DEFAULT now();

-- Legacy temporary-stock tables may have stricter NOT NULL columns from the
-- old location-bound model. The new collaboration model keeps virtual stock
-- as WIP quantity only; location/work-order/operation snapshots are optional.
ALTER TABLE virtual_inventory
    ALTER COLUMN location_id DROP NOT NULL,
    ALTER COLUMN location_no DROP NOT NULL,
    ALTER COLUMN location_name DROP NOT NULL,
    ALTER COLUMN work_order_no DROP NOT NULL,
    ALTER COLUMN operation_id DROP NOT NULL,
    ALTER COLUMN operation_name DROP NOT NULL;

UPDATE virtual_inventory
SET available_quantity = COALESCE(NULLIF(available_quantity, 0), quantity, 0),
    original_quantity = COALESCE(NULLIF(original_quantity, 0), quantity, 0)
WHERE COALESCE(available_quantity, 0) = 0
   OR COALESCE(original_quantity, 0) = 0;

CREATE INDEX IF NOT EXISTS idx_virtual_location_operation
    ON virtual_location (operation_id);

CREATE INDEX IF NOT EXISTS idx_virtual_inventory_available
    ON virtual_inventory (part_id, operation_id, status, available_quantity);

CREATE INDEX IF NOT EXISTS idx_virtual_inventory_callback_ref
    ON virtual_inventory (callback_ref);

CREATE UNIQUE INDEX IF NOT EXISTS uk_virtual_inventory_source_event
    ON virtual_inventory (source_system, biz_event_id)
    WHERE source_system IS NOT NULL AND biz_event_id IS NOT NULL;

DO $$
BEGIN
    IF to_regclass('public.virtual_flow') IS NOT NULL
       AND to_regclass('public.virtual_flow_legacy') IS NULL THEN
        ALTER TABLE virtual_flow RENAME TO virtual_flow_legacy;
    END IF;
END $$;

COMMIT;
