BEGIN;

CREATE TABLE IF NOT EXISTS public.receive_site (
    id BIGSERIAL PRIMARY KEY,
    site_code VARCHAR(50) NOT NULL,
    site_name VARCHAR(200) NOT NULL,
    site_type VARCHAR(50) NOT NULL,
    ref_id BIGINT,
    province_code VARCHAR(50),
    city_code VARCHAR(50),
    district_code VARCHAR(50),
    address VARCHAR(500),
    contact_name VARCHAR(100),
    contact_phone VARCHAR(30),
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    remark TEXT,
    created_by BIGINT,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_by BIGINT,
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    is_deleted SMALLINT DEFAULT 0
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_receive_site_site_code
    ON public.receive_site (site_code);

CREATE INDEX IF NOT EXISTS idx_receive_site_site_type
    ON public.receive_site (site_type);

CREATE INDEX IF NOT EXISTS idx_receive_site_ref_id
    ON public.receive_site (ref_id);

ALTER TABLE public.purchase_request_split_group
    ADD COLUMN IF NOT EXISTS receive_site_id BIGINT,
    ADD COLUMN IF NOT EXISTS receive_site_name VARCHAR(200),
    ADD COLUMN IF NOT EXISTS receive_site_type VARCHAR(50),
    ADD COLUMN IF NOT EXISTS receive_address_snapshot VARCHAR(500);

CREATE INDEX IF NOT EXISTS idx_purchase_request_split_group_receive_site
    ON public.purchase_request_split_group (receive_site_id);

CREATE TABLE IF NOT EXISTS public.supplier_receive_site_priority (
    id BIGSERIAL PRIMARY KEY,
    supplier_id BIGINT NOT NULL,
    receive_site_id BIGINT NOT NULL,
    priority_level INTEGER NOT NULL DEFAULT 9,
    priority_type VARCHAR(50) NOT NULL DEFAULT 'normal',
    remark TEXT,
    created_by BIGINT,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_by BIGINT,
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    is_deleted SMALLINT DEFAULT 0
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_supplier_receive_site_priority_supplier_site
    ON public.supplier_receive_site_priority (supplier_id, receive_site_id);

CREATE INDEX IF NOT EXISTS idx_supplier_receive_site_priority_site
    ON public.supplier_receive_site_priority (receive_site_id);

CREATE INDEX IF NOT EXISTS idx_supplier_receive_site_priority_site_level
    ON public.supplier_receive_site_priority (receive_site_id, priority_level);

ALTER TABLE public.partner
    ADD COLUMN IF NOT EXISTS province_code VARCHAR(50),
    ADD COLUMN IF NOT EXISTS city_code VARCHAR(50),
    ADD COLUMN IF NOT EXISTS district_code VARCHAR(50),
    ADD COLUMN IF NOT EXISTS address VARCHAR(500);

COMMIT;
