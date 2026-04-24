-- 第三阶段补充：钢料需求自动同步物料主数据
-- 目标：
-- 1. material 支持保存库存识别键，避免钢料重复生成主数据
-- 2. material_requirement 补齐物料主数据关联字段

ALTER TABLE material
    ADD COLUMN IF NOT EXISTS inventory_identity_key VARCHAR(300);

CREATE INDEX IF NOT EXISTS idx_material_inventory_identity_key
    ON material (inventory_identity_key);

ALTER TABLE material_requirement
    ADD COLUMN IF NOT EXISTS material_id BIGINT;

ALTER TABLE material_requirement
    ADD COLUMN IF NOT EXISTS material_specification VARCHAR(200);

CREATE INDEX IF NOT EXISTS idx_material_requirement_material_id
    ON material_requirement (material_id);
