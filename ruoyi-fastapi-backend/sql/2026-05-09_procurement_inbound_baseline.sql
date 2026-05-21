BEGIN;

-- Procurement inbound baseline:
-- remove runtime schema dependency for inbound assignment sync path
-- by formalizing procurement-related inbound detail / batch / allocation columns.

ALTER TABLE material_inbound_detail
    ADD COLUMN IF NOT EXISTS supplier_delivery_id BIGINT,
    ADD COLUMN IF NOT EXISTS supplier_delivery_detail_id BIGINT,
    ADD COLUMN IF NOT EXISTS material_requirement_id BIGINT,
    ADD COLUMN IF NOT EXISTS material_category VARCHAR(50),
    ADD COLUMN IF NOT EXISTS ownership_mode_snapshot VARCHAR(50),
    ADD COLUMN IF NOT EXISTS scope_type VARCHAR(30),
    ADD COLUMN IF NOT EXISTS shared_group_code VARCHAR(50),
    ADD COLUMN IF NOT EXISTS board_part_code VARCHAR(100),
    ADD COLUMN IF NOT EXISTS board_part_name VARCHAR(200),
    ADD COLUMN IF NOT EXISTS inventory_identity_key VARCHAR(300),
    ADD COLUMN IF NOT EXISTS length NUMERIC(10, 3),
    ADD COLUMN IF NOT EXISTS width NUMERIC(10, 3),
    ADD COLUMN IF NOT EXISTS height NUMERIC(10, 3),
    ADD COLUMN IF NOT EXISTS weight NUMERIC(10, 3),
    ADD COLUMN IF NOT EXISTS assigned_quantity NUMERIC(10, 3),
    ADD COLUMN IF NOT EXISTS unassigned_quantity NUMERIC(10, 3),
    ADD COLUMN IF NOT EXISTS assignment_status VARCHAR(50);

ALTER TABLE material_batch
    ADD COLUMN IF NOT EXISTS inbound_detail_id BIGINT,
    ADD COLUMN IF NOT EXISTS material_requirement_id BIGINT,
    ADD COLUMN IF NOT EXISTS material_category VARCHAR(50),
    ADD COLUMN IF NOT EXISTS ownership_mode_snapshot VARCHAR(50),
    ADD COLUMN IF NOT EXISTS scope_type VARCHAR(30),
    ADD COLUMN IF NOT EXISTS shared_group_code VARCHAR(50),
    ADD COLUMN IF NOT EXISTS board_part_code VARCHAR(100),
    ADD COLUMN IF NOT EXISTS board_part_name VARCHAR(200),
    ADD COLUMN IF NOT EXISTS inventory_identity_key VARCHAR(300),
    ADD COLUMN IF NOT EXISTS length NUMERIC(10, 3),
    ADD COLUMN IF NOT EXISTS width NUMERIC(10, 3),
    ADD COLUMN IF NOT EXISTS height NUMERIC(10, 3),
    ADD COLUMN IF NOT EXISTS weight NUMERIC(10, 3),
    ADD COLUMN IF NOT EXISTS assigned_quantity NUMERIC(10, 3),
    ADD COLUMN IF NOT EXISTS unassigned_quantity NUMERIC(10, 3),
    ADD COLUMN IF NOT EXISTS assignment_status VARCHAR(50),
    ADD COLUMN IF NOT EXISTS mold_id BIGINT,
    ADD COLUMN IF NOT EXISTS mold_no VARCHAR(50),
    ADD COLUMN IF NOT EXISTS part_id BIGINT,
    ADD COLUMN IF NOT EXISTS part_name VARCHAR(100);

ALTER TABLE inbound_allocation
    ADD COLUMN IF NOT EXISTS source_type VARCHAR(50),
    ADD COLUMN IF NOT EXISTS ownership_mode_snapshot VARCHAR(50),
    ADD COLUMN IF NOT EXISTS target_requirement_type VARCHAR(50),
    ADD COLUMN IF NOT EXISTS target_requirement_id BIGINT,
    ADD COLUMN IF NOT EXISTS material_requirement_id BIGINT;

COMMIT;
