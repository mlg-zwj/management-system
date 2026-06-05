-- Align warehouse master data and inventory flow with the agreed collaboration model.
--
-- Model summary:
-- 1. warehouse is the master list for all stock containers.
-- 2. warehouse_kind distinguishes physical warehouses from virtual/logical warehouses.
-- 3. business_scope tells which business module normally uses the warehouse.
-- 4. default_inventory_type is only a default/recommendation for part inventory, not the source of truth.
-- 5. part_inventory.inventory_type remains the source of truth for semi-finished / finished inventory.
-- 6. part_inventory_flow records every cross-table inventory movement so management-system and
--    mold-scheduling can be traced by callback_ref.
--
-- PostgreSQL script. Safe to run repeatedly.

BEGIN;

ALTER TABLE warehouse
    ADD COLUMN IF NOT EXISTS warehouse_kind varchar(20),
    ADD COLUMN IF NOT EXISTS business_scope varchar(30),
    ADD COLUMN IF NOT EXISTS default_inventory_type varchar(30),
    ADD COLUMN IF NOT EXISTS location_enabled smallint,
    ADD COLUMN IF NOT EXISTS is_system smallint;

UPDATE warehouse
SET warehouse_kind = COALESCE(warehouse_kind, 'physical')
WHERE warehouse_kind IS NULL;

UPDATE warehouse
SET business_scope = COALESCE(
    business_scope,
    CASE
        WHEN warehouse_type IN (1, 2, 3, 6, 7) THEN 'material'
        WHEN warehouse_type IN (4, 5) THEN 'part'
        ELSE 'general'
    END
)
WHERE business_scope IS NULL;

UPDATE warehouse
SET default_inventory_type = COALESCE(
    default_inventory_type,
    CASE
        WHEN warehouse_type = 4 THEN 'semi_finished'
        WHEN warehouse_type = 5 THEN 'finished'
        ELSE NULL
    END
)
WHERE default_inventory_type IS NULL
  AND warehouse_type IN (4, 5);

UPDATE warehouse
SET location_enabled = COALESCE(location_enabled, CASE WHEN warehouse_kind = 'virtual' THEN 0 ELSE 1 END)
WHERE location_enabled IS NULL;

UPDATE warehouse
SET is_system = COALESCE(is_system, 0)
WHERE is_system IS NULL;

ALTER TABLE warehouse
    ALTER COLUMN warehouse_kind SET DEFAULT 'physical',
    ALTER COLUMN business_scope SET DEFAULT 'general',
    ALTER COLUMN location_enabled SET DEFAULT 1,
    ALTER COLUMN is_system SET DEFAULT 0,
    ALTER COLUMN warehouse_kind SET NOT NULL,
    ALTER COLUMN business_scope SET NOT NULL,
    ALTER COLUMN location_enabled SET NOT NULL,
    ALTER COLUMN is_system SET NOT NULL;

ALTER TABLE warehouse
    DROP CONSTRAINT IF EXISTS ck_warehouse_kind,
    ADD CONSTRAINT ck_warehouse_kind
        CHECK (warehouse_kind IN ('physical', 'virtual'));

ALTER TABLE warehouse
    DROP CONSTRAINT IF EXISTS ck_warehouse_business_scope,
    ADD CONSTRAINT ck_warehouse_business_scope
        CHECK (business_scope IN ('material', 'part', 'general'));

ALTER TABLE warehouse
    DROP CONSTRAINT IF EXISTS ck_warehouse_default_inventory_type,
    ADD CONSTRAINT ck_warehouse_default_inventory_type
        CHECK (default_inventory_type IS NULL OR default_inventory_type IN ('semi_finished', 'finished'));

ALTER TABLE warehouse
    DROP CONSTRAINT IF EXISTS ck_warehouse_location_enabled,
    ADD CONSTRAINT ck_warehouse_location_enabled
        CHECK (location_enabled IN (0, 1));

ALTER TABLE warehouse
    DROP CONSTRAINT IF EXISTS ck_warehouse_is_system,
    ADD CONSTRAINT ck_warehouse_is_system
        CHECK (is_system IN (0, 1));

CREATE INDEX IF NOT EXISTS idx_warehouse_kind_scope
    ON warehouse (warehouse_kind, business_scope);

CREATE INDEX IF NOT EXISTS idx_warehouse_default_inventory_type
    ON warehouse (default_inventory_type);

-- Optional default warehouses. Adjust names/codes before running if your site already has naming rules.
INSERT INTO warehouse (
    warehouse_no,
    warehouse_name,
    warehouse_type,
    warehouse_kind,
    business_scope,
    default_inventory_type,
    location_enabled,
    is_system,
    status,
    remark,
    created_at,
    is_deleted
)
VALUES
    ('WH-MAT-DEFAULT', '物料库', 1, 'physical', 'material', NULL, 1, 0, 1, '默认物料实体库，可按实际库区改名', now(), 0),
    ('WH-SF-DEFAULT', '半成品库', 4, 'physical', 'part', 'semi_finished', 1, 0, 1, '默认半成品实体库，库存类别仍以 part_inventory.inventory_type 为准', now(), 0),
    ('WH-FG-DEFAULT', '成品库', 5, 'physical', 'part', 'finished', 1, 0, 1, '默认成品实体库，库存类别仍以 part_inventory.inventory_type 为准', now(), 0),
    ('VW-WIP-DEFAULT', '虚拟库', 4, 'virtual', 'part', NULL, 0, 1, 1, '默认虚拟/WIP逻辑库，用于工序现场、临时流转、委外衔接', now(), 0)
ON CONFLICT (warehouse_no) DO UPDATE
SET warehouse_name = EXCLUDED.warehouse_name,
    warehouse_kind = EXCLUDED.warehouse_kind,
    business_scope = EXCLUDED.business_scope,
    default_inventory_type = EXCLUDED.default_inventory_type,
    location_enabled = EXCLUDED.location_enabled,
    is_system = EXCLUDED.is_system,
    status = EXCLUDED.status,
    remark = EXCLUDED.remark,
    updated_at = now();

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
    remark text,
    created_by bigint,
    created_at timestamp without time zone DEFAULT now()
);

ALTER TABLE part_inventory_flow
    DROP CONSTRAINT IF EXISTS ck_part_inventory_flow_flow_type,
    ADD CONSTRAINT ck_part_inventory_flow_flow_type
        CHECK (flow_type IN ('inbound', 'outbound', 'transfer', 'adjust'));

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

ALTER TABLE part_inventory_flow
    DROP CONSTRAINT IF EXISTS ck_part_inventory_flow_inventory_type,
    ADD CONSTRAINT ck_part_inventory_flow_inventory_type
        CHECK (inventory_type IS NULL OR inventory_type IN ('semi_finished', 'finished', 'virtual', 'material'));

CREATE UNIQUE INDEX IF NOT EXISTS uk_part_inventory_flow_source_event_key
    ON part_inventory_flow (source_event_key)
    WHERE source_event_key IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_part_inventory_flow_callback_ref
    ON part_inventory_flow (callback_ref);

CREATE INDEX IF NOT EXISTS idx_part_inventory_flow_business_type
    ON part_inventory_flow (business_type);

CREATE INDEX IF NOT EXISTS idx_part_inventory_flow_inventory
    ON part_inventory_flow (inventory_type, inventory_id);

CREATE INDEX IF NOT EXISTS idx_part_inventory_flow_source_order
    ON part_inventory_flow (source_system, source_order_no);

COMMENT ON COLUMN warehouse.warehouse_type IS
    '历史仓库类型字段，仅保留兼容；不再作为半成品/成品库存类别判断依据';

COMMENT ON COLUMN warehouse.warehouse_kind IS
    '库性质：physical-实体库，virtual-虚拟/逻辑库';

COMMENT ON COLUMN warehouse.business_scope IS
    '业务用途：material-物料，part-零件，general-通用';

COMMENT ON COLUMN warehouse.default_inventory_type IS
    '默认零件库存类别：semi_finished-半成品，finished-成品；仅作默认推荐，实际以 part_inventory.inventory_type 为准';

COMMENT ON COLUMN warehouse.location_enabled IS
    '是否启用库位：0-否，1-是';

COMMENT ON COLUMN warehouse.is_system IS
    '是否系统内置库：0-否，1-是';

COMMENT ON TABLE part_inventory_flow IS
    '零件库存流转流水，用于串联半成品、成品、虚拟库、委外和跨系统回调';

COMMENT ON COLUMN part_inventory_flow.source_event_key IS
    '业务幂等键，建议格式为 callbackRef:businessType:returnSeq/outboundNo';

COMMENT ON COLUMN part_inventory_flow.callback_ref IS
    '跨系统回调关联键，表示单次委外或单次库存协同实例';

COMMIT;
