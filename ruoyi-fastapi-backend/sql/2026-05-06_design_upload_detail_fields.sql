ALTER TABLE purchase_request_detail
ADD COLUMN IF NOT EXISTS material_mark VARCHAR(100);

COMMENT ON COLUMN purchase_request_detail.material_mark IS '钢料材质牌号';

ALTER TABLE purchase_request_detail
ADD COLUMN IF NOT EXISTS material_type VARCHAR(50);

COMMENT ON COLUMN purchase_request_detail.material_type IS '钢料材料类型：方料/圆料/圆环';

ALTER TABLE purchase_request_detail
ADD COLUMN IF NOT EXISTS brand VARCHAR(128);

COMMENT ON COLUMN purchase_request_detail.brand IS '品牌：国产/进口';

ALTER TABLE purchase_request_detail
ADD COLUMN IF NOT EXISTS post_treatment VARCHAR(20);

COMMENT ON COLUMN purchase_request_detail.post_treatment IS '后处理：是/否';

ALTER TABLE purchase_request_detail
ALTER COLUMN weight TYPE NUMERIC(10, 3);

COMMENT ON COLUMN purchase_request_detail.weight IS '钢料重量 kg';
