BEGIN;

ALTER TABLE public.project
ADD COLUMN IF NOT EXISTS actual_start_date timestamp(0);

COMMENT ON COLUMN public.project.actual_start_date IS '实际开始日期';

UPDATE public.project
SET actual_start_date = production_end_date
WHERE actual_start_date IS NULL
  AND production_end_date IS NOT NULL;

ALTER TABLE public.mold
ADD COLUMN IF NOT EXISTS actual_start_time timestamp(0);

COMMENT ON COLUMN public.mold.actual_start_time IS '实际开始时间';

UPDATE public.mold
SET actual_start_time = production_end_time
WHERE actual_start_time IS NULL
  AND production_end_time IS NOT NULL;

COMMIT;
