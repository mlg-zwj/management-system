-- Preview orphan material records whose mold or part link no longer exists.
SELECT COUNT(*) AS orphan_material_count
FROM material m
LEFT JOIN mold mo
    ON m.mold_id = mo.id
   AND COALESCE(mo.is_deleted, 0) = 0
LEFT JOIN part p
    ON m.part_id = p.id
   AND COALESCE(p.is_deleted, 0) = 0
WHERE COALESCE(m.is_deleted, 0) = 0
  AND (
    (m.mold_id IS NOT NULL AND mo.id IS NULL)
    OR (m.part_id IS NOT NULL AND p.id IS NULL)
  );

-- Soft-delete orphan materials so they disappear from material management lists.
UPDATE material m
SET is_deleted = 1
WHERE COALESCE(m.is_deleted, 0) = 0
  AND (
    (m.mold_id IS NOT NULL AND NOT EXISTS (
        SELECT 1
        FROM mold mo
        WHERE mo.id = m.mold_id
          AND COALESCE(mo.is_deleted, 0) = 0
    ))
    OR (m.part_id IS NOT NULL AND NOT EXISTS (
        SELECT 1
        FROM part p
        WHERE p.id = m.part_id
          AND COALESCE(p.is_deleted, 0) = 0
    ))
  );

-- Recheck remaining active material count after cleanup.
SELECT COUNT(*) AS active_material_count
FROM material
WHERE COALESCE(is_deleted, 0) = 0;
