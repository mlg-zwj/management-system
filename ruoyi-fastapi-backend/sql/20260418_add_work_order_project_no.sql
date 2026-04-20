ALTER TABLE work_order
    ADD COLUMN IF NOT EXISTS project_no VARCHAR(50);

COMMENT ON COLUMN public.work_order.project_no IS '项目编号';
