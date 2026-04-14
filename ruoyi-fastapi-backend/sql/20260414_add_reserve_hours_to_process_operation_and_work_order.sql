ALTER TABLE public.process_operation
    ADD COLUMN IF NOT EXISTS reserve_hours NUMERIC(10, 2);

COMMENT ON COLUMN public.process_operation.reserve_hours IS '预留时间(小时)';

ALTER TABLE public.work_order
    ADD COLUMN IF NOT EXISTS reserve_hours NUMERIC(10, 2);

COMMENT ON COLUMN public.work_order.reserve_hours IS '预留时间(小时)';
