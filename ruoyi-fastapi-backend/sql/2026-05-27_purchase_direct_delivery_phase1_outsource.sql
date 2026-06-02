ALTER TABLE purchase_direct_delivery
    ALTER COLUMN outsource_processor_id DROP NOT NULL,
    ADD COLUMN IF NOT EXISTS receive_site_id bigint,
    ADD COLUMN IF NOT EXISTS receive_site_name varchar(200),
    ADD COLUMN IF NOT EXISTS receive_site_type varchar(50),
    ADD COLUMN IF NOT EXISTS external_order_no varchar(100),
    ADD COLUMN IF NOT EXISTS external_receiver_name varchar(200),
    ADD COLUMN IF NOT EXISTS external_receiver_address varchar(500),
    ADD COLUMN IF NOT EXISTS virtual_inbound_id bigint,
    ADD COLUMN IF NOT EXISTS virtual_outbound_id bigint,
    ADD COLUMN IF NOT EXISTS inbound_unit_price numeric(12, 4),
    ADD COLUMN IF NOT EXISTS outbound_unit_price numeric(12, 4),
    ADD COLUMN IF NOT EXISTS inbound_amount numeric(14, 2),
    ADD COLUMN IF NOT EXISTS outbound_amount numeric(14, 2),
    ADD COLUMN IF NOT EXISTS price_diff_amount numeric(14, 2);

COMMENT ON COLUMN purchase_direct_delivery.receive_site_id IS 'receive site id';
COMMENT ON COLUMN purchase_direct_delivery.receive_site_name IS 'receive site name';
COMMENT ON COLUMN purchase_direct_delivery.receive_site_type IS 'receive site type';
COMMENT ON COLUMN purchase_direct_delivery.external_order_no IS 'external EO order no';
COMMENT ON COLUMN purchase_direct_delivery.external_receiver_name IS 'external receiver name';
COMMENT ON COLUMN purchase_direct_delivery.external_receiver_address IS 'external receiver address';
COMMENT ON COLUMN purchase_direct_delivery.virtual_inbound_id IS 'virtual inbound id';
COMMENT ON COLUMN purchase_direct_delivery.virtual_outbound_id IS 'virtual outbound id';
COMMENT ON COLUMN purchase_direct_delivery.price_diff_amount IS 'virtual stock flow price diff amount';
