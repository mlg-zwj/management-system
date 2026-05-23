-- Normalize material_density.material_mark to uppercase storage.
-- Run after reviewing duplicate groups. When two rows differ only by case/spaces,
-- the lowest id is kept and later duplicates are removed.

WITH ranked AS (
    SELECT
        id,
        upper(replace(trim(material_mark), ' ', '')) AS normalized_mark,
        row_number() OVER (
            PARTITION BY upper(replace(trim(material_mark), ' ', ''))
            ORDER BY id
        ) AS rn
    FROM public.material_density
)
DELETE FROM public.material_density target
USING ranked
WHERE target.id = ranked.id
  AND ranked.rn > 1;

UPDATE public.material_density
SET material_mark = upper(replace(trim(material_mark), ' ', '')),
    updated_at = CURRENT_TIMESTAMP
WHERE material_mark <> upper(replace(trim(material_mark), ' ', ''));
