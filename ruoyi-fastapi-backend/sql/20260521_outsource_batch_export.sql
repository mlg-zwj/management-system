-- 委外批次第三阶段：按批次导出 Excel 所需字段与权限

ALTER TABLE outsource_batch_item ADD COLUMN IF NOT EXISTS material VARCHAR(100);
ALTER TABLE outsource_batch_item ADD COLUMN IF NOT EXISTS length NUMERIC(14, 2);
ALTER TABLE outsource_batch_item ADD COLUMN IF NOT EXISTS width NUMERIC(14, 2);
ALTER TABLE outsource_batch_item ADD COLUMN IF NOT EXISTS height NUMERIC(14, 2);
ALTER TABLE outsource_batch_item ADD COLUMN IF NOT EXISTS theoretical_weight NUMERIC(14, 3);
ALTER TABLE outsource_batch_item ADD COLUMN IF NOT EXISTS heat_treatment VARCHAR(100);
ALTER TABLE outsource_batch_item ADD COLUMN IF NOT EXISTS request_line_remark TEXT;
ALTER TABLE outsource_batch_item ADD COLUMN IF NOT EXISTS required_ship_date DATE;
ALTER TABLE outsource_batch_item ADD COLUMN IF NOT EXISTS required_receive_date DATE;

COMMENT ON COLUMN outsource_batch_item.material IS '材质快照';
COMMENT ON COLUMN outsource_batch_item.length IS '长快照';
COMMENT ON COLUMN outsource_batch_item.width IS '宽快照';
COMMENT ON COLUMN outsource_batch_item.height IS '高快照';
COMMENT ON COLUMN outsource_batch_item.theoretical_weight IS '理论重量快照';
COMMENT ON COLUMN outsource_batch_item.heat_treatment IS '热处理快照';
COMMENT ON COLUMN outsource_batch_item.request_line_remark IS '请购行备注快照';
COMMENT ON COLUMN outsource_batch_item.required_ship_date IS '需求发货日期快照';
COMMENT ON COLUMN outsource_batch_item.required_receive_date IS '需求收货日期快照';

INSERT INTO "public"."sys_menu" VALUES
(2055, '委外批次导出', 2050, 5, '#', '', '', '', 1, 0, 'F', '0', '0', 'system:outsourceBatch:export', '#', 'admin', '2026-05-21 00:00:00', '', NULL, '')
ON CONFLICT (menu_id) DO NOTHING;
