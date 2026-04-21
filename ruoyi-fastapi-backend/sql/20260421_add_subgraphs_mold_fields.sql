ALTER TABLE public.subgraphs
    ADD COLUMN IF NOT EXISTS mold_no varchar(50),
    ADD COLUMN IF NOT EXISTS mold_name varchar(200);

COMMENT ON COLUMN public.subgraphs.mold_no IS '模具编号';
COMMENT ON COLUMN public.subgraphs.mold_name IS '模具名称';

WITH job_mold AS (
    SELECT
        j.job_id,
        COALESCE(
            regexp_match(upper(COALESCE(j.prt_file_name, '')), '(M[0-9]+).*?[- .]?P([0-9]+)'),
            regexp_match(upper(COALESCE(j.dwg_file_name, '')), '(M[0-9]+).*?[- .]?P([0-9]+)')
        ) AS mold_match
    FROM public.jobs j
)
UPDATE public.subgraphs s
SET mold_no = jm.mold_match[1] || '-P' || jm.mold_match[2]
FROM job_mold jm
WHERE s.job_id = jm.job_id
  AND jm.mold_match IS NOT NULL
  AND (s.mold_no IS NULL OR btrim(s.mold_no) = '');

-- 说明：
-- 1. 当前外部库没有现成的 mold_name 来源，所以本补丁只回填 mold_no。
-- 2. 未匹配到文件名规则的记录会保留空值，后续可由上游补充明确字段后再回填。
