-- 第三阶段数据变更（PostgreSQL）
-- 目标：补齐组装 -> 试模 -> 交付生命周期联动所需字段

ALTER TABLE public.mold
    ADD COLUMN IF NOT EXISTS trial_status SMALLINT DEFAULT 0,
    ADD COLUMN IF NOT EXISTS trial_count SMALLINT DEFAULT 0,
    ADD COLUMN IF NOT EXISTS trial_date TIMESTAMP,
    ADD COLUMN IF NOT EXISTS trial_result TEXT;

COMMENT ON COLUMN public.mold.trial_status IS '试模状态：0-待试模 1-试模中 2-试模成功 3-试模失败';
COMMENT ON COLUMN public.mold.trial_count IS '试模次数';
COMMENT ON COLUMN public.mold.trial_date IS '最近试模日期';
COMMENT ON COLUMN public.mold.trial_result IS '试模结果/问题描述';

ALTER TABLE public.trial_mold
    ADD COLUMN IF NOT EXISTS trial_result TEXT;

COMMENT ON COLUMN public.trial_mold.trial_result IS '试模结果/问题描述';
