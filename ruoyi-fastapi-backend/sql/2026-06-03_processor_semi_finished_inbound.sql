-- Preserve outsource delivery context on processor inbound details so confirmed inbound
-- can split part outsource to finished inventory and operation outsource to semi-finished inventory.

ALTER TABLE public.material_inbound_detail
    ADD COLUMN IF NOT EXISTS processor_delivery_id bigint,
    ADD COLUMN IF NOT EXISTS processor_delivery_detail_id bigint,
    ADD COLUMN IF NOT EXISTS outsource_order_id bigint,
    ADD COLUMN IF NOT EXISTS outsource_scope varchar(20),
    ADD COLUMN IF NOT EXISTS is_last_operation smallint,
    ADD COLUMN IF NOT EXISTS process_id bigint,
    ADD COLUMN IF NOT EXISTS process_name varchar(200),
    ADD COLUMN IF NOT EXISTS operation_id bigint,
    ADD COLUMN IF NOT EXISTS operation_name varchar(200);

CREATE INDEX IF NOT EXISTS idx_material_inbound_detail_processor_delivery
    ON public.material_inbound_detail (processor_delivery_id, processor_delivery_detail_id);

CREATE INDEX IF NOT EXISTS idx_material_inbound_detail_outsource_scope
    ON public.material_inbound_detail (outsource_scope);

COMMENT ON COLUMN public.material_inbound_detail.processor_delivery_id IS '加工商发货单ID，当前来源为委外批次ID';
COMMENT ON COLUMN public.material_inbound_detail.processor_delivery_detail_id IS '加工商发货明细ID，当前来源为委外批次明细ID';
COMMENT ON COLUMN public.material_inbound_detail.outsource_order_id IS '委外工单ID';
COMMENT ON COLUMN public.material_inbound_detail.outsource_scope IS '委外范围：part-零件委外，operation-工序委外';
COMMENT ON COLUMN public.material_inbound_detail.operation_id IS '工序委外回厂对应的工序ID';
COMMENT ON COLUMN public.material_inbound_detail.operation_name IS '工序委外回厂对应的工序名称';
