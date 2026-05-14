-- Fix H250238 generated project numbers from P01 style to P1 style.
-- Use this only if rows like M250238-P01...M250238-P09 have already been imported.
-- It updates only H250238 extension rows whose remark starts with 'H250238扩展数据：'.

BEGIN;

WITH mapping(old_no, new_no) AS (
    VALUES
        ('M250238-P01', 'M250238-P1'),
        ('M250238-P02', 'M250238-P2'),
        ('M250238-P03', 'M250238-P3'),
        ('M250238-P04', 'M250238-P4'),
        ('M250238-P05', 'M250238-P5'),
        ('M250238-P06', 'M250238-P6'),
        ('M250238-P07', 'M250238-P7'),
        ('M250238-P08', 'M250238-P8'),
        ('M250238-P09', 'M250238-P9')
)
UPDATE public.project p
SET
    project_no = m.new_no,
    updated_at = CURRENT_TIMESTAMP
FROM mapping m
WHERE p.project_no = m.old_no
  AND p.contract_no = 'H250238'
  AND COALESCE(p.is_deleted, 0) = 0
  AND p.remark LIKE 'H250238扩展数据：%'
  AND NOT EXISTS (
      SELECT 1
      FROM public.project exists_p
      WHERE exists_p.project_no = m.new_no
        AND exists_p.id <> p.id
  );

COMMIT;
