-- 2026-04-16
-- Purpose:
-- 1) Add material_supplier relation table for many-to-many material/supplier maintenance.
-- 2) Keep material.supplier_id/supplier_name as the default supplier snapshot.
-- 3) Backfill existing material default suppliers into material_supplier.

CREATE TABLE IF NOT EXISTS public.material_supplier (
    id BIGSERIAL PRIMARY KEY,
    material_id BIGINT NOT NULL,
    material_no VARCHAR(50),
    material_name VARCHAR(200),
    supplier_id BIGINT NOT NULL,
    supplier_name VARCHAR(200) NOT NULL,
    is_default SMALLINT DEFAULT 0,
    priority INTEGER DEFAULT 100,
    unit_price NUMERIC(18, 4),
    lead_days INTEGER,
    min_order_qty NUMERIC(18, 3),
    status VARCHAR(20) DEFAULT 'active',
    remark TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP,
    is_deleted SMALLINT DEFAULT 0,
    created_by BIGINT,
    updated_by BIGINT
);

COMMENT ON TABLE public.material_supplier IS '物料供应商关系表';
COMMENT ON COLUMN public.material_supplier.material_id IS '物料ID';
COMMENT ON COLUMN public.material_supplier.material_no IS '物料编号';
COMMENT ON COLUMN public.material_supplier.material_name IS '物料名称';
COMMENT ON COLUMN public.material_supplier.supplier_id IS '供应商ID';
COMMENT ON COLUMN public.material_supplier.supplier_name IS '供应商名称';
COMMENT ON COLUMN public.material_supplier.is_default IS '是否默认供应商';
COMMENT ON COLUMN public.material_supplier.priority IS '优先级，数字越小越优先';
COMMENT ON COLUMN public.material_supplier.unit_price IS '采购单价';
COMMENT ON COLUMN public.material_supplier.lead_days IS '交期天数';
COMMENT ON COLUMN public.material_supplier.min_order_qty IS '最小起订量';
COMMENT ON COLUMN public.material_supplier.status IS '状态：active/inactive';

CREATE UNIQUE INDEX IF NOT EXISTS ux_material_supplier_material_supplier
    ON public.material_supplier (material_id, supplier_id)
    WHERE COALESCE(is_deleted, 0) = 0;

CREATE INDEX IF NOT EXISTS idx_material_supplier_material_id
    ON public.material_supplier (material_id)
    WHERE COALESCE(is_deleted, 0) = 0;

CREATE INDEX IF NOT EXISTS idx_material_supplier_supplier_id
    ON public.material_supplier (supplier_id)
    WHERE COALESCE(is_deleted, 0) = 0;

-- Backfill legacy material default supplier as relation rows.
INSERT INTO public.material_supplier (
    material_id,
    material_no,
    material_name,
    supplier_id,
    supplier_name,
    is_default,
    priority,
    unit_price,
    status,
    created_at,
    is_deleted
)
SELECT
    m.id,
    m.material_no,
    m.material_name,
    m.supplier_id,
    COALESCE(NULLIF(m.supplier_name, ''), p.partner_name),
    1,
    1,
    m.unit_price,
    'active',
    CURRENT_TIMESTAMP,
    0
FROM public.material m
LEFT JOIN public.partner p ON p.id = m.supplier_id
WHERE m.supplier_id IS NOT NULL
  AND COALESCE(m.is_deleted, 0) = 0
  AND NOT EXISTS (
      SELECT 1
      FROM public.material_supplier ms
      WHERE ms.material_id = m.id
        AND ms.supplier_id = m.supplier_id
        AND COALESCE(ms.is_deleted, 0) = 0
  );

-- Normalize default supplier snapshot from relation table.
WITH default_supplier AS (
    SELECT DISTINCT ON (ms.material_id)
        ms.material_id,
        ms.supplier_id,
        ms.supplier_name
    FROM public.material_supplier ms
    WHERE COALESCE(ms.is_deleted, 0) = 0
      AND ms.status = 'active'
      AND COALESCE(ms.is_default, 0) = 1
    ORDER BY ms.material_id, COALESCE(ms.priority, 100), ms.id
)
UPDATE public.material m
SET supplier_id = ds.supplier_id,
    supplier_name = ds.supplier_name,
    updated_at = CURRENT_TIMESTAMP
FROM default_supplier ds
WHERE m.id = ds.material_id
  AND (
      m.supplier_id IS DISTINCT FROM ds.supplier_id
      OR m.supplier_name IS DISTINCT FROM ds.supplier_name
  );
