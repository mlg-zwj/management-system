-- 委外原料发货：增加采购直发相关字段
-- 物料库/半成品库发货时 delivery_status 默认 'shipped'
-- 采购直发发货时 delivery_status 为 'pending'，供应商确认发货后更新为 'shipped'

ALTER TABLE entrust_material_shipments
  ADD COLUMN IF NOT EXISTS ship_to_name VARCHAR(255),
  ADD COLUMN IF NOT EXISTS ship_to_address TEXT,
  ADD COLUMN IF NOT EXISTS ship_to_contact VARCHAR(64),
  ADD COLUMN IF NOT EXISTS ship_to_phone VARCHAR(32),
  ADD COLUMN IF NOT EXISTS delivery_status VARCHAR(32) DEFAULT 'shipped';

COMMENT ON COLUMN entrust_material_shipments.ship_to_name IS '送货目标-公司名（采购直发时为加工商）';
COMMENT ON COLUMN entrust_material_shipments.ship_to_address IS '送货目标-完整地址';
COMMENT ON COLUMN entrust_material_shipments.ship_to_contact IS '送货目标-联系人';
COMMENT ON COLUMN entrust_material_shipments.ship_to_phone IS '送货目标-电话';
COMMENT ON COLUMN entrust_material_shipments.delivery_status IS '发货状态：shipped=已发货/pending=待供应商发货';
