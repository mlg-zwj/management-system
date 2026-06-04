-- 供料处理：增加 source_type 字段，支持物料库/半成品库/采购直发区分
-- 对应需求：加工商接单后根据委外类型+工序位置判断供料来源

-- 1. 原料发货单增加 source_type
ALTER TABLE entrust_material_shipments
    ADD COLUMN IF NOT EXISTS source_type varchar(32) NOT NULL DEFAULT 'material_stock';

COMMENT ON COLUMN entrust_material_shipments.source_type IS '供料来源：material_stock-物料库 semi_finished_stock-半成品库 purchase_direct-采购直发';

-- 2. 工单表增加 outsource_type，记录委外类型方便查询
ALTER TABLE entrust_outsource_orders
    ADD COLUMN IF NOT EXISTS outsource_type varchar(20) DEFAULT 'part';

COMMENT ON COLUMN entrust_outsource_orders.outsource_type IS '委外类型：part-零件委外 operation-工序委外';
