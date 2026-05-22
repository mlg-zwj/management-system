-- Split rules only describe grouping. Supplier ranking/candidates are sourced from supplier-specific tables.
ALTER TABLE public.purchase_request_supplier_match_rule
    DROP COLUMN IF EXISTS supplier_id,
    DROP COLUMN IF EXISTS supplier_name,
    DROP COLUMN IF EXISTS supplier_code;
