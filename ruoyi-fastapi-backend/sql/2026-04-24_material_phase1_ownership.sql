-- 第一阶段：物料归属方式与分配可用口径
-- 适用库：PostgreSQL

BEGIN;

ALTER TABLE public.material
    ADD COLUMN IF NOT EXISTS ownership_mode VARCHAR(50);

COMMENT ON COLUMN public.material.ownership_mode IS '归属方式：direct_assign-直接归属，allocate_after_inbound-分配可用';

-- 钢料默认直接归属，其余物料默认分配可用。
UPDATE public.material
SET ownership_mode = CASE
    WHEN COALESCE(material_category, '') = 'steel_plate' THEN 'direct_assign'
    WHEN COALESCE(category, '') = '钢料' THEN 'direct_assign'
    ELSE 'allocate_after_inbound'
END
WHERE ownership_mode IS NULL
   OR btrim(ownership_mode) = '';

ALTER TABLE public.material
    DROP COLUMN IF EXISTS allocation_required;

COMMIT;
