-- Inspect active duplicate material identities before adding the unique index.
SELECT
    inventory_identity_key,
    COUNT(*) AS row_count,
    STRING_AGG(id::text, ',' ORDER BY id) AS material_ids
FROM public.material
WHERE COALESCE(is_deleted, 0) = 0
  AND COALESCE(BTRIM(inventory_identity_key), '') <> ''
GROUP BY inventory_identity_key
HAVING COUNT(*) > 1
ORDER BY row_count DESC, inventory_identity_key;

-- Apply only after duplicate active rows are merged or soft-deleted.
CREATE UNIQUE INDEX IF NOT EXISTS ux_material_inventory_identity_key_active
ON public.material (inventory_identity_key)
WHERE COALESCE(is_deleted, 0) = 0
  AND COALESCE(BTRIM(inventory_identity_key), '') <> '';
