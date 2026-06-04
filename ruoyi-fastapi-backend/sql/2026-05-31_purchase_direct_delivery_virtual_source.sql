ALTER TABLE purchase_direct_delivery
    ALTER COLUMN purchase_order_id DROP NOT NULL,
    ALTER COLUMN purchase_order_detail_id DROP NOT NULL,
    ADD COLUMN IF NOT EXISTS source_type varchar(40) DEFAULT 'purchase_order_detail',
    ADD COLUMN IF NOT EXISTS import_source varchar(50),
    ADD COLUMN IF NOT EXISTS warehouse_id bigint,
    ADD COLUMN IF NOT EXISTS stock_batch_id bigint,
    ADD COLUMN IF NOT EXISTS inventory_item_id bigint,
    ADD COLUMN IF NOT EXISTS real_outbound_id bigint,
    ADD COLUMN IF NOT EXISTS real_outbound_detail_id bigint;

UPDATE purchase_direct_delivery
SET source_type = 'purchase_order_detail'
WHERE source_type IS NULL OR source_type = '';

COMMENT ON COLUMN purchase_direct_delivery.source_type IS 'source type: purchase_order_detail/material_stock';
COMMENT ON COLUMN purchase_direct_delivery.import_source IS 'compatible import source, for example eo_json';
COMMENT ON COLUMN purchase_direct_delivery.warehouse_id IS 'warehouse id for material stock source';
COMMENT ON COLUMN purchase_direct_delivery.stock_batch_id IS 'stock batch id for material stock source';
COMMENT ON COLUMN purchase_direct_delivery.inventory_item_id IS 'inventory item id for material stock source';
COMMENT ON COLUMN purchase_direct_delivery.real_outbound_id IS 'real outbound order id for material stock source';
COMMENT ON COLUMN purchase_direct_delivery.real_outbound_detail_id IS 'real outbound detail id for material stock source';
