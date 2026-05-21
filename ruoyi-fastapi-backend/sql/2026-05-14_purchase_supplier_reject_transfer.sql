ALTER TABLE public.purchase_request_split_group
  ADD COLUMN IF NOT EXISTS source_group_id int8,
  ADD COLUMN IF NOT EXISTS source_order_id int8,
  ADD COLUMN IF NOT EXISTS source_order_no varchar(100),
  ADD COLUMN IF NOT EXISTS transfer_from_supplier_id int8,
  ADD COLUMN IF NOT EXISTS transfer_from_supplier_name varchar(200),
  ADD COLUMN IF NOT EXISTS transfer_reason varchar(500);

COMMENT ON COLUMN public.purchase_request_split_group.source_group_id IS '转单来源拆单组ID';
COMMENT ON COLUMN public.purchase_request_split_group.source_order_id IS '转单来源采购订单ID';
COMMENT ON COLUMN public.purchase_request_split_group.source_order_no IS '转单来源采购订单号';
COMMENT ON COLUMN public.purchase_request_split_group.transfer_from_supplier_id IS '转单来源供应商ID';
COMMENT ON COLUMN public.purchase_request_split_group.transfer_from_supplier_name IS '转单来源供应商名称';
COMMENT ON COLUMN public.purchase_request_split_group.transfer_reason IS '转单原因';

CREATE TABLE IF NOT EXISTS public.purchase_reject_transfer_task (
  id bigserial PRIMARY KEY,
  source_group_id int8,
  source_group_no varchar(100),
  source_order_id int8 NOT NULL,
  source_order_no varchar(100),
  request_id int8,
  request_no varchar(100),
  rejected_supplier_id int8,
  rejected_supplier_name varchar(200),
  reject_reason varchar(500),
  status varchar(50) NOT NULL DEFAULT 'pending_transfer',
  recommended_supplier_id int8,
  recommended_supplier_name varchar(200),
  target_group_id int8,
  target_group_no varchar(100),
  target_order_id int8,
  target_order_no varchar(100),
  handled_by int8,
  handled_by_name varchar(100),
  handled_at timestamp(6),
  remark varchar(500),
  created_by int8,
  created_at timestamp(6) DEFAULT now(),
  updated_by int8,
  updated_at timestamp(6),
  is_deleted int2 DEFAULT 0
);

CREATE TABLE IF NOT EXISTS public.purchase_reject_transfer_task_detail (
  id bigserial PRIMARY KEY,
  task_id int8 NOT NULL,
  source_order_detail_id int8 NOT NULL,
  request_detail_id int8,
  source_group_detail_id int8,
  material_no varchar(100),
  material_name varchar(200),
  specification varchar(500),
  part_name varchar(200),
  transfer_quantity numeric(18, 3) DEFAULT 0,
  unit_price numeric(18, 4),
  total_price numeric(18, 2),
  target_group_detail_id int8,
  target_order_detail_id int8,
  created_at timestamp(6) DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_purchase_reject_transfer_source_order
  ON public.purchase_reject_transfer_task(source_order_id);

CREATE INDEX IF NOT EXISTS idx_purchase_reject_transfer_status
  ON public.purchase_reject_transfer_task(status);

CREATE INDEX IF NOT EXISTS idx_purchase_reject_transfer_detail_task
  ON public.purchase_reject_transfer_task_detail(task_id);

COMMENT ON TABLE public.purchase_reject_transfer_task IS '供应商拒单转单任务';
COMMENT ON TABLE public.purchase_reject_transfer_task_detail IS '供应商拒单转单任务明细';
