BEGIN;

ALTER TABLE public.purchase_request_group_supplier_candidate
    ADD COLUMN IF NOT EXISTS site_priority_level INTEGER,
    ADD COLUMN IF NOT EXISTS site_priority_type VARCHAR(50),
    ADD COLUMN IF NOT EXISTS ranking_reason VARCHAR(50);

CREATE INDEX IF NOT EXISTS idx_purchase_request_group_supplier_candidate_site_priority
    ON public.purchase_request_group_supplier_candidate (split_group_id, site_priority_level, rank_no);

COMMIT;
