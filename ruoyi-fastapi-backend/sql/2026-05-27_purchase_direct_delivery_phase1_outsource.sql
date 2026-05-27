BEGIN;

ALTER TABLE purchase_direct_delivery
    ALTER COLUMN outsource_processor_id DROP NOT NULL;

ALTER TABLE purchase_direct_delivery
    ADD COLUMN IF NOT EXISTS external_order_no VARCHAR(100),
    ADD COLUMN IF NOT EXISTS receive_site_id BIGINT,
    ADD COLUMN IF NOT EXISTS receive_site_name VARCHAR(200),
    ADD COLUMN IF NOT EXISTS receive_site_type VARCHAR(50),
    ADD COLUMN IF NOT EXISTS external_receiver_name VARCHAR(200),
    ADD COLUMN IF NOT EXISTS external_receiver_address VARCHAR(500),
    ADD COLUMN IF NOT EXISTS virtual_inbound_id BIGINT,
    ADD COLUMN IF NOT EXISTS virtual_outbound_id BIGINT,
    ADD COLUMN IF NOT EXISTS inbound_unit_price NUMERIC(12, 4),
    ADD COLUMN IF NOT EXISTS outbound_unit_price NUMERIC(12, 4),
    ADD COLUMN IF NOT EXISTS inbound_amount NUMERIC(14, 2),
    ADD COLUMN IF NOT EXISTS outbound_amount NUMERIC(14, 2),
    ADD COLUMN IF NOT EXISTS price_diff_amount NUMERIC(14, 2);

COMMENT ON COLUMN purchase_direct_delivery.delivery_no IS 'external delivery no';
COMMENT ON COLUMN purchase_direct_delivery.outsource_processor_id IS 'external receiver partner id, nullable';
COMMENT ON COLUMN purchase_direct_delivery.outsource_processor_name IS 'external receiver partner name snapshot';
COMMENT ON COLUMN purchase_direct_delivery.receive_site_id IS 'receive site id snapshot';
COMMENT ON COLUMN purchase_direct_delivery.receive_site_name IS 'receive site name snapshot';
COMMENT ON COLUMN purchase_direct_delivery.receive_site_type IS 'receive site type snapshot';
COMMENT ON COLUMN purchase_direct_delivery.external_order_no IS 'external EO order no';
COMMENT ON COLUMN purchase_direct_delivery.external_receiver_name IS 'external receiver name snapshot';
COMMENT ON COLUMN purchase_direct_delivery.external_receiver_address IS 'external receiver address snapshot';
COMMENT ON COLUMN purchase_direct_delivery.processor_confirmed_qty IS 'external receiver confirmed quantity';
COMMENT ON COLUMN purchase_direct_delivery.processor_confirm_time IS 'external receiver confirm time';
COMMENT ON COLUMN purchase_direct_delivery.company_confirmed_qty IS 'company confirmed quantity';
COMMENT ON COLUMN purchase_direct_delivery.company_confirm_time IS 'company confirm time';
COMMENT ON COLUMN purchase_direct_delivery.virtual_inbound_id IS 'virtual inbound flow id';
COMMENT ON COLUMN purchase_direct_delivery.virtual_outbound_id IS 'virtual outbound flow id';
COMMENT ON COLUMN purchase_direct_delivery.inbound_unit_price IS 'virtual inbound unit price';
COMMENT ON COLUMN purchase_direct_delivery.outbound_unit_price IS 'virtual outbound unit price';
COMMENT ON COLUMN purchase_direct_delivery.inbound_amount IS 'virtual inbound amount';
COMMENT ON COLUMN purchase_direct_delivery.outbound_amount IS 'virtual outbound amount';
COMMENT ON COLUMN purchase_direct_delivery.price_diff_amount IS 'virtual outbound - inbound amount';

COMMIT;
