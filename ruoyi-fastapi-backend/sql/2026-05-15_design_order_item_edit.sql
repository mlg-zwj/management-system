ALTER TABLE purchase_request_detail
ADD COLUMN IF NOT EXISTS design_modify_reason VARCHAR(500),
ADD COLUMN IF NOT EXISTS design_modify_at TIMESTAMP,
ADD COLUMN IF NOT EXISTS design_modify_by BIGINT;

COMMENT ON COLUMN purchase_request_detail.design_modify_reason IS '设计订单明细修改原因';
COMMENT ON COLUMN purchase_request_detail.design_modify_at IS '设计订单明细最近修改时间';
COMMENT ON COLUMN purchase_request_detail.design_modify_by IS '设计订单明细最近修改人';
