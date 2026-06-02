-- Supplier delivery destination snapshot migration.
-- Keep this script idempotent so it can be applied safely in local and deployed databases.

ALTER TABLE public.purchase_supplier_delivery
    ADD COLUMN IF NOT EXISTS receive_mode VARCHAR(30),
    ADD COLUMN IF NOT EXISTS receive_site_id BIGINT,
    ADD COLUMN IF NOT EXISTS receive_site_name VARCHAR(200),
    ADD COLUMN IF NOT EXISTS receive_site_type VARCHAR(50),
    ADD COLUMN IF NOT EXISTS receiver_partner_id BIGINT,
    ADD COLUMN IF NOT EXISTS receiver_partner_name VARCHAR(200),
    ADD COLUMN IF NOT EXISTS receiver_address VARCHAR(500),
    ADD COLUMN IF NOT EXISTS source_direct_delivery_id BIGINT;

COMMENT ON COLUMN public.purchase_supplier_delivery.receive_mode IS
    'receive mode: company_warehouse factory receive, direct_to_outsource outsource delivery';
COMMENT ON COLUMN public.purchase_supplier_delivery.receive_site_id IS 'receive site id snapshot';
COMMENT ON COLUMN public.purchase_supplier_delivery.receive_site_name IS 'receive site name snapshot';
COMMENT ON COLUMN public.purchase_supplier_delivery.receive_site_type IS 'receive site type snapshot: factory/outsource';
COMMENT ON COLUMN public.purchase_supplier_delivery.receiver_partner_id IS 'receiver partner id snapshot';
COMMENT ON COLUMN public.purchase_supplier_delivery.receiver_partner_name IS 'receiver partner name snapshot';
COMMENT ON COLUMN public.purchase_supplier_delivery.receiver_address IS 'receiver address snapshot';
COMMENT ON COLUMN public.purchase_supplier_delivery.source_direct_delivery_id IS 'source purchase direct delivery id when the whole delivery maps to one direct delivery';

ALTER TABLE public.purchase_supplier_delivery_detail
    ADD COLUMN IF NOT EXISTS receive_mode VARCHAR(30),
    ADD COLUMN IF NOT EXISTS receive_site_id BIGINT,
    ADD COLUMN IF NOT EXISTS source_direct_delivery_id BIGINT;

COMMENT ON COLUMN public.purchase_supplier_delivery_detail.receive_mode IS 'receive mode snapshot';
COMMENT ON COLUMN public.purchase_supplier_delivery_detail.receive_site_id IS 'receive site id snapshot';
COMMENT ON COLUMN public.purchase_supplier_delivery_detail.source_direct_delivery_id IS 'source purchase direct delivery id';

UPDATE public.purchase_supplier_delivery
SET receive_mode = 'company_warehouse'
WHERE receive_mode IS NULL
  AND COALESCE(is_deleted, 0) != 1;

UPDATE public.purchase_supplier_delivery_detail psdd
SET
    receive_mode = COALESCE(psdd.receive_mode, psd.receive_mode, 'company_warehouse'),
    receive_site_id = COALESCE(psdd.receive_site_id, psd.receive_site_id)
FROM public.purchase_supplier_delivery psd
WHERE psd.id = psdd.delivery_id
  AND (psdd.receive_mode IS NULL OR psdd.receive_site_id IS NULL)
  AND COALESCE(psd.is_deleted, 0) != 1;

CREATE INDEX IF NOT EXISTS idx_psd_receive_mode
    ON public.purchase_supplier_delivery (receive_mode);

CREATE INDEX IF NOT EXISTS idx_psd_receive_site_id
    ON public.purchase_supplier_delivery (receive_site_id);

CREATE INDEX IF NOT EXISTS idx_psdd_receive_mode
    ON public.purchase_supplier_delivery_detail (receive_mode);

CREATE INDEX IF NOT EXISTS idx_psdd_source_direct_delivery_id
    ON public.purchase_supplier_delivery_detail (source_direct_delivery_id);
