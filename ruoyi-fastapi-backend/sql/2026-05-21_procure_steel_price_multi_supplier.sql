BEGIN;

CREATE TABLE IF NOT EXISTS public.procure_steel_price_supplier (
    id BIGSERIAL PRIMARY KEY,
    steel_price_id BIGINT NOT NULL,
    supplier_id BIGINT NOT NULL,
    supplier_code VARCHAR(50),
    supplier_name VARCHAR(200),
    is_primary SMALLINT DEFAULT 0,
    created_by BIGINT,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_by BIGINT,
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    is_deleted SMALLINT DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_procure_steel_price_supplier_price
    ON public.procure_steel_price_supplier (steel_price_id, is_deleted);

CREATE UNIQUE INDEX IF NOT EXISTS uk_procure_steel_price_supplier_active
    ON public.procure_steel_price_supplier (steel_price_id, supplier_id)
    WHERE is_deleted = 0;

WITH ranked AS (
    SELECT
        id,
        material_mark,
        unit_price,
        ROW_NUMBER() OVER (
            PARTITION BY material_mark, unit_price
            ORDER BY updated_at DESC NULLS LAST, created_at DESC NULLS LAST, id DESC
        ) AS rn,
        FIRST_VALUE(id) OVER (
            PARTITION BY material_mark, unit_price
            ORDER BY updated_at DESC NULLS LAST, created_at DESC NULLS LAST, id DESC
        ) AS canonical_id
    FROM public.procure_steel_price
    WHERE is_deleted = 0
),
source_rows AS (
    SELECT
        r.canonical_id AS steel_price_id,
        p.supplier_id,
        p.supplier_code,
        p.supplier_name,
        CASE WHEN p.id = r.canonical_id THEN 1 ELSE 0 END AS is_primary
    FROM ranked r
    JOIN public.procure_steel_price p ON p.id = r.id
    WHERE p.supplier_id IS NOT NULL
)
INSERT INTO public.procure_steel_price_supplier (
    steel_price_id,
    supplier_id,
    supplier_code,
    supplier_name,
    is_primary
)
SELECT DISTINCT ON (steel_price_id, supplier_id)
    steel_price_id,
    supplier_id,
    supplier_code,
    supplier_name,
    is_primary
FROM source_rows
ORDER BY steel_price_id, supplier_id, is_primary DESC
ON CONFLICT DO NOTHING;

WITH ranked AS (
    SELECT
        id,
        ROW_NUMBER() OVER (
            PARTITION BY material_mark, unit_price
            ORDER BY updated_at DESC NULLS LAST, created_at DESC NULLS LAST, id DESC
        ) AS rn
    FROM public.procure_steel_price
    WHERE is_deleted = 0
)
UPDATE public.procure_steel_price p
SET is_deleted = 1
FROM ranked r
WHERE p.id = r.id
  AND r.rn > 1;

CREATE UNIQUE INDEX IF NOT EXISTS uk_procure_steel_price_active_material_price
    ON public.procure_steel_price (material_mark, unit_price)
    WHERE is_deleted = 0;

COMMIT;
