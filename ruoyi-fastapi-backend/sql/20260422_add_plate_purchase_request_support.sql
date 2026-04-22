ALTER TABLE public.purchase_request_detail
    ADD COLUMN IF NOT EXISTS material_requirement_id bigint,
    ADD COLUMN IF NOT EXISTS scope_type varchar(30),
    ADD COLUMN IF NOT EXISTS shared_group_code varchar(50),
    ADD COLUMN IF NOT EXISTS board_part_code varchar(100),
    ADD COLUMN IF NOT EXISTS board_part_name varchar(200),
    ADD COLUMN IF NOT EXISTS length numeric(10, 3),
    ADD COLUMN IF NOT EXISTS width numeric(10, 3),
    ADD COLUMN IF NOT EXISTS height numeric(10, 3),
    ADD COLUMN IF NOT EXISTS weight numeric(10, 3);

COMMENT ON COLUMN public.purchase_request.request_type IS '申请类型：1-BOM驱动，2-手动申请，3-板料采购';
COMMENT ON COLUMN public.purchase_request_detail.material_requirement_id IS '板料需求ID';
COMMENT ON COLUMN public.purchase_request_detail.scope_type IS '需求范围：part/shared_group/mold_common';
COMMENT ON COLUMN public.purchase_request_detail.shared_group_code IS '共料组编码';
COMMENT ON COLUMN public.purchase_request_detail.board_part_code IS '拼料板零件编号';
COMMENT ON COLUMN public.purchase_request_detail.board_part_name IS '拼料板零件名称';
COMMENT ON COLUMN public.purchase_request_detail.length IS '长度(mm)';
COMMENT ON COLUMN public.purchase_request_detail.width IS '宽度(mm)';
COMMENT ON COLUMN public.purchase_request_detail.height IS '高度(mm)';
COMMENT ON COLUMN public.purchase_request_detail.weight IS '重量(KG)';
