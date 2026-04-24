-- 第五阶段：工单生成与预占改造
-- 目标：
-- 1. 工单预占落到 inbound_allocation 维度
-- 2. 支持回溯工单占用了哪一笔归属/分配料

ALTER TABLE work_order_material_reservation
    ADD COLUMN IF NOT EXISTS inbound_allocation_id BIGINT;

ALTER TABLE work_order_material_reservation
    ADD COLUMN IF NOT EXISTS allocation_source_type VARCHAR(50);

ALTER TABLE work_order_material_reservation
    ADD COLUMN IF NOT EXISTS ownership_mode_snapshot VARCHAR(50);

ALTER TABLE work_order_material_reservation
    ADD COLUMN IF NOT EXISTS target_requirement_type VARCHAR(50);

ALTER TABLE work_order_material_reservation
    ADD COLUMN IF NOT EXISTS target_requirement_id BIGINT;

ALTER TABLE work_order_material_reservation
    ADD COLUMN IF NOT EXISTS material_requirement_id BIGINT;

ALTER TABLE work_order_material_reservation
    ADD COLUMN IF NOT EXISTS bom_id BIGINT;

ALTER TABLE work_order_material_reservation
    ADD COLUMN IF NOT EXISTS batch_no VARCHAR(50);

CREATE INDEX IF NOT EXISTS idx_work_order_material_reservation_allocation_id
    ON work_order_material_reservation (inbound_allocation_id);

CREATE INDEX IF NOT EXISTS idx_work_order_material_reservation_bom_id
    ON work_order_material_reservation (bom_id);
