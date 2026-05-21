BEGIN;

ALTER TABLE public.purchase_request_supplier_match_rule
    ADD COLUMN IF NOT EXISTS category_name VARCHAR(200),
    ADD COLUMN IF NOT EXISTS match_scope VARCHAR(50),
    ADD COLUMN IF NOT EXISTS group_prefix VARCHAR(50);

UPDATE public.purchase_request_supplier_match_rule
SET category_name = legacy_category_name
WHERE category_name IS NULL
  AND legacy_category_name IS NOT NULL;

ALTER TABLE public.purchase_request_split_group
    ALTER COLUMN supplier_id DROP NOT NULL,
    ALTER COLUMN mold_id DROP NOT NULL,
    ADD COLUMN IF NOT EXISTS group_uid VARCHAR(100),
    ADD COLUMN IF NOT EXISTS group_name VARCHAR(200),
    ADD COLUMN IF NOT EXISTS biz_type VARCHAR(50),
    ADD COLUMN IF NOT EXISTS category_name VARCHAR(200),
    ADD COLUMN IF NOT EXISTS match_rule_ids JSONB DEFAULT '[]'::jsonb,
    ADD COLUMN IF NOT EXISTS split_status VARCHAR(50) DEFAULT 'grouped';

UPDATE public.purchase_request_split_group
SET group_uid = CONCAT('MS-', request_id, '-', id)
WHERE group_uid IS NULL;

UPDATE public.purchase_request_split_group
SET category_name = CASE
        WHEN group_name LIKE '钢料-%' THEN SUBSTRING(group_name FROM 4)
        WHEN group_name LIKE '五金-%' THEN SUBSTRING(group_name FROM 4)
        ELSE group_name
    END
WHERE category_name IS NULL
  AND group_name IS NOT NULL;

CREATE UNIQUE INDEX IF NOT EXISTS ux_purchase_request_split_group_uid
    ON public.purchase_request_split_group (group_uid)
    WHERE group_uid IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_purchase_request_split_group_request_biz
    ON public.purchase_request_split_group (request_id, biz_type);

ALTER TABLE public.purchase_request_split_group_detail
    ADD COLUMN IF NOT EXISTS material_no VARCHAR(100),
    ADD COLUMN IF NOT EXISTS material_name VARCHAR(255),
    ADD COLUMN IF NOT EXISTS specification VARCHAR(500),
    ADD COLUMN IF NOT EXISTS material_mark VARCHAR(200),
    ADD COLUMN IF NOT EXISTS match_keyword VARCHAR(200),
    ADD COLUMN IF NOT EXISTS match_rule_id BIGINT,
    ADD COLUMN IF NOT EXISTS match_reason TEXT;

CREATE INDEX IF NOT EXISTS idx_purchase_request_split_group_detail_group
    ON public.purchase_request_split_group_detail (group_id);

CREATE INDEX IF NOT EXISTS idx_purchase_request_split_group_detail_request_detail
    ON public.purchase_request_split_group_detail (request_detail_id);

CREATE TABLE IF NOT EXISTS public.purchase_request_group_supplier_candidate (
    id BIGSERIAL PRIMARY KEY,
    request_id BIGINT NOT NULL,
    split_group_id BIGINT NOT NULL,
    group_uid VARCHAR(100),
    biz_type VARCHAR(50),
    category_name VARCHAR(200),
    partner_id BIGINT NOT NULL,
    partner_name VARCHAR(255),
    rank_no INTEGER DEFAULT 0,
    match_score NUMERIC(12, 4) DEFAULT 0,
    price_score NUMERIC(12, 4) DEFAULT 0,
    delivery_score NUMERIC(12, 4) DEFAULT 0,
    quality_score NUMERIC(12, 4) DEFAULT 0,
    cooperation_score NUMERIC(12, 4) DEFAULT 0,
    total_score NUMERIC(12, 4) DEFAULT 0,
    price NUMERIC(18, 4),
    status VARCHAR(50) DEFAULT 'pending',
    source_type VARCHAR(50),
    match_rule_id BIGINT,
    match_reason TEXT,
    metadata JSONB DEFAULT '{}'::jsonb,
    created_by BIGINT,
    updated_by BIGINT,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_purchase_request_group_supplier_candidate_group_partner
    ON public.purchase_request_group_supplier_candidate (split_group_id, partner_id);

CREATE INDEX IF NOT EXISTS idx_purchase_request_group_supplier_candidate_request
    ON public.purchase_request_group_supplier_candidate (request_id);

CREATE INDEX IF NOT EXISTS idx_purchase_request_group_supplier_candidate_group_uid
    ON public.purchase_request_group_supplier_candidate (group_uid);

COMMIT;
