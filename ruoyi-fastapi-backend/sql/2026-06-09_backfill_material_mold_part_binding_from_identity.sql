WITH parsed AS (
    SELECT
        material.id AS material_id,
        substring(material.inventory_identity_key FROM 'mold:([^|]+)') AS mold_no,
        substring(material.inventory_identity_key FROM 'part:([^|]+)') AS part_no
    FROM public.material
    WHERE COALESCE(material.is_deleted, 0) = 0
      AND (material.mold_id IS NULL OR material.part_id IS NULL)
      AND material.inventory_identity_key LIKE 'mold:%|part:%'
),
matched AS (
    SELECT
        parsed.material_id,
        mold.id AS mold_id,
        part.id AS part_id
    FROM parsed
    JOIN public.mold
      ON UPPER(TRIM(mold.mold_no)) = UPPER(TRIM(parsed.mold_no))
     AND COALESCE(mold.is_deleted, 0) = 0
    LEFT JOIN public.part
      ON part.mold_id = mold.id
     AND UPPER(TRIM(part.part_no)) = UPPER(TRIM(parsed.part_no))
     AND COALESCE(part.is_deleted, 0) = 0
    WHERE COALESCE(parsed.mold_no, '') <> ''
      AND COALESCE(parsed.part_no, '') <> ''
)
UPDATE public.material AS material
SET
    mold_id = COALESCE(material.mold_id, matched.mold_id),
    part_id = COALESCE(material.part_id, matched.part_id),
    updated_at = NOW()
FROM matched
WHERE material.id = matched.material_id
  AND (material.mold_id IS NULL OR material.part_id IS NULL);
