-- Backfill mold.project_id for mold ZIP imports whose mold number embeds the project number.
-- Example: mold_no M250238-P4 -> project_no M250238.
-- PostgreSQL script. Safe to run repeatedly.

BEGIN;

UPDATE public.mold AS m
   SET project_id = p.id,
       project_no = p.project_no,
       updated_at = now()
  FROM public.project AS p
 WHERE COALESCE(m.is_deleted, 0) = 0
   AND m.project_id IS NULL
   AND p.project_no IS NOT NULL
   AND (
       NULLIF(BTRIM(m.project_no), '') = p.project_no
       OR (
           POSITION('-' IN COALESCE(m.mold_no, '')) > 1
           AND SPLIT_PART(UPPER(BTRIM(m.mold_no)), '-', 1) = UPPER(BTRIM(p.project_no))
       )
   );

COMMIT;
