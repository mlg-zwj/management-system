CREATE TABLE IF NOT EXISTS public.purchase_supplier_delivery_change_log (
    id BIGSERIAL PRIMARY KEY,
    delivery_id BIGINT NOT NULL,
    delivery_no VARCHAR(50),
    change_type VARCHAR(30),
    before_payload TEXT,
    after_payload TEXT,
    change_reason VARCHAR(500),
    changed_by BIGINT,
    changed_by_name VARCHAR(100),
    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_psd_change_log_delivery_id
    ON public.purchase_supplier_delivery_change_log (delivery_id);

CREATE INDEX IF NOT EXISTS idx_psd_change_log_changed_at
    ON public.purchase_supplier_delivery_change_log (changed_at);
