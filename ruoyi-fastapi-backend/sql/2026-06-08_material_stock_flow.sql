CREATE TABLE IF NOT EXISTS public.material_stock_flow (
    id bigserial PRIMARY KEY,
    flow_no varchar(64) NOT NULL UNIQUE,
    flow_type varchar(20) NOT NULL,
    business_type varchar(50) NOT NULL,
    outbound_flag varchar(50),
    source_type varchar(50),
    source_id bigint,
    source_no varchar(100),
    source_line_id bigint,
    related_flow_id bigint,
    material_id bigint,
    material_no varchar(50),
    material_name varchar(200),
    specification varchar(200),
    unit varchar(20),
    quantity numeric(12, 3) NOT NULL DEFAULT 0,
    supplier_id bigint,
    supplier_name varchar(200),
    outsource_id bigint,
    outsource_name varchar(200),
    order_id bigint,
    order_no varchar(100),
    mold_no varchar(50),
    part_no varchar(64),
    part_name varchar(200),
    operator_id bigint,
    operator_name varchar(100),
    flow_time timestamp NOT NULL DEFAULT now(),
    remark text,
    created_at timestamp NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_material_stock_flow_source_line
    ON public.material_stock_flow (business_type, source_line_id, flow_type);

CREATE INDEX IF NOT EXISTS idx_material_stock_flow_time
    ON public.material_stock_flow (flow_time DESC);

COMMENT ON TABLE public.material_stock_flow IS '物料库对账流水';
COMMENT ON COLUMN public.material_stock_flow.flow_type IS 'inbound-入库 outbound-出库';
COMMENT ON COLUMN public.material_stock_flow.business_type IS '业务类型，例如 purchase_direct_to_outsource';
COMMENT ON COLUMN public.material_stock_flow.outbound_flag IS '出库标志，例如 outsource-委外';
