-- 标准物料绑定模具/零件
-- 目标：
-- 1. 物料主数据支持绑定模具
-- 2. 物料主数据支持绑定零件

ALTER TABLE material
    ADD COLUMN IF NOT EXISTS mold_id BIGINT;

ALTER TABLE material
    ADD COLUMN IF NOT EXISTS part_id BIGINT;

CREATE INDEX IF NOT EXISTS idx_material_mold_id
    ON material (mold_id);

CREATE INDEX IF NOT EXISTS idx_material_part_id
    ON material (part_id);
