-- Align part inventory with the agreed model:
-- 1. warehouse = real warehouse master data
-- 2. part_inventory.inventory_type = semi_finished / finished
-- 3. virtual inventory stays in virtual_inventory / virtual_location
-- 4. remove the newly-created WL02/WL03 test warehouses and their test inventory
--
-- PostgreSQL script. Review the preview SELECTs before committing in production.

BEGIN;

-- Preview data that will be removed.
SELECT
    pi.id,
    pi.inventory_no,
    pi.inventory_type,
    pi.warehouse_id,
    pi.warehouse_no,
    pi.warehouse_name,
    pi.mold_no,
    pi.part_no,
    pi.quantity,
    pi.status
FROM part_inventory pi
WHERE pi.warehouse_no IN ('WL02', 'WL03')
ORDER BY pi.id;

SELECT
    w.id,
    w.warehouse_no,
    w.warehouse_name,
    w.warehouse_type,
    w.status,
    w.is_deleted
FROM warehouse w
WHERE w.warehouse_no IN ('WL02', 'WL03')
ORDER BY w.id;

-- Remove test inventory created under the old "semi-finished warehouse / finished warehouse" model.
DELETE FROM part_inventory
WHERE warehouse_no IN ('WL02', 'WL03');

-- Remove the test warehouses that encoded inventory category as warehouse master data.
DELETE FROM warehouse
WHERE warehouse_no IN ('WL02', 'WL03');

-- Keep existing status for compatibility, but add explicit inventory/quality dimensions.
ALTER TABLE part_inventory
    ADD COLUMN IF NOT EXISTS inventory_status varchar(30),
    ADD COLUMN IF NOT EXISTS quality_status varchar(30);

UPDATE part_inventory
SET quality_status = COALESCE(quality_status, status, 'pending_quality')
WHERE quality_status IS NULL;

UPDATE part_inventory
SET inventory_status = COALESCE(
    inventory_status,
    CASE
        WHEN COALESCE(status, 'pending_quality') = 'qualified' THEN 'available'
        ELSE 'locked'
    END
)
WHERE inventory_status IS NULL;

ALTER TABLE part_inventory
    ALTER COLUMN quality_status SET DEFAULT 'pending_quality',
    ALTER COLUMN inventory_status SET DEFAULT 'locked',
    ALTER COLUMN quality_status SET NOT NULL,
    ALTER COLUMN inventory_status SET NOT NULL;

-- Operation snapshots and cross-system trace fields required by the outsource collaboration flow.
ALTER TABLE part_inventory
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
    ADD COLUMN IF NOT EXISTS target_operation_name varchar(200);

-- Optional real warehouse location snapshots for semi-finished/finished inventory.
-- If warehouse location management is not enabled yet, these columns may remain null.
ALTER TABLE part_inventory
    ADD COLUMN IF NOT EXISTS location_id bigint,
    ADD COLUMN IF NOT EXISTS location_no varchar(100),
    ADD COLUMN IF NOT EXISTS location_name varchar(200);

-- Update constraints to match the new model.
ALTER TABLE part_inventory
    DROP CONSTRAINT IF EXISTS ck_part_inventory_inventory_type,
    ADD CONSTRAINT ck_part_inventory_inventory_type
        CHECK ((inventory_type)::text = ANY (ARRAY['semi_finished', 'finished']));

ALTER TABLE part_inventory
    DROP CONSTRAINT IF EXISTS ck_part_inventory_inventory_status,
    ADD CONSTRAINT ck_part_inventory_inventory_status
        CHECK ((inventory_status)::text = ANY (ARRAY['locked', 'available', 'waiting_full_return', 'depleted', 'quality_hold']));

ALTER TABLE part_inventory
    DROP CONSTRAINT IF EXISTS ck_part_inventory_quality_status,
    ADD CONSTRAINT ck_part_inventory_quality_status
        CHECK ((quality_status)::text = ANY (ARRAY['pending_quality', 'qualified', 'unqualified']));

ALTER TABLE part_inventory
    DROP CONSTRAINT IF EXISTS ck_part_inventory_source_type,
    ADD CONSTRAINT ck_part_inventory_source_type
        CHECK (
            source_type IS NULL
            OR (source_type)::text = ANY (
                ARRAY['outsource', 'outsource_start', 'outsource_inbound', 'production', 'manual']
            )
        );

CREATE INDEX IF NOT EXISTS idx_part_inventory_callback_ref
    ON part_inventory (callback_ref);

CREATE INDEX IF NOT EXISTS idx_part_inventory_inventory_status
    ON part_inventory (inventory_status);

CREATE INDEX IF NOT EXISTS idx_part_inventory_quality_status
    ON part_inventory (quality_status);

CREATE INDEX IF NOT EXISTS idx_part_inventory_source_order
    ON part_inventory (source_system, source_order_no);

COMMENT ON COLUMN warehouse.warehouse_type IS
    '仓库类型：仅表示实际仓库业务分类，不用于区分半成品/成品库存';

COMMENT ON COLUMN part_inventory.inventory_type IS
    '库存类别：semi_finished-半成品，finished-成品';

COMMENT ON COLUMN part_inventory.inventory_status IS
    '库存状态：locked-锁定，available-可用，waiting_full_return-等待全部回齐，depleted-已扣完，quality_hold-质量锁定';

COMMENT ON COLUMN part_inventory.quality_status IS
    '质检状态：pending_quality-待质检，qualified-合格，unqualified-不合格';

COMMIT;
