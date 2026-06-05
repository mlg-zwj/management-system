-- Backfill purchase order header mold_no from details when all non-empty detail mold_no values are identical.
-- This preserves display-only mold numbers for orders whose mold master data is not yet available.

WITH unique_detail_mold AS (
    SELECT
        pod.order_id,
        MIN(TRIM(pod.mold_no)) AS mold_no,
        COUNT(DISTINCT NULLIF(TRIM(pod.mold_no), '')) AS mold_no_count
    FROM purchase_order_detail pod
    WHERE NULLIF(TRIM(COALESCE(pod.mold_no, '')), '') IS NOT NULL
    GROUP BY pod.order_id
)
UPDATE purchase_order po
SET
    mold_no = unique_detail_mold.mold_no,
    updated_at = NOW()
FROM unique_detail_mold
WHERE po.id = unique_detail_mold.order_id
  AND unique_detail_mold.mold_no_count = 1
  AND NULLIF(TRIM(COALESCE(po.mold_no, '')), '') IS NULL;
