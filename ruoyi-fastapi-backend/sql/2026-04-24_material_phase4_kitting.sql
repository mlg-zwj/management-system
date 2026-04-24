-- 第四阶段：齐套判断改造
-- 目标：
-- 1. 齐套判断从“总库存口径”切换为“指定料口径”
-- 2. 物料齐套检查明细支持保存总库存、已归属/已分配、未分配、已预占等快照字段

ALTER TABLE material_check_detail
    ADD COLUMN IF NOT EXISTS total_stock_quantity NUMERIC(10, 3) DEFAULT 0;

ALTER TABLE material_check_detail
    ADD COLUMN IF NOT EXISTS assigned_quantity NUMERIC(10, 3) DEFAULT 0;

ALTER TABLE material_check_detail
    ADD COLUMN IF NOT EXISTS unassigned_quantity NUMERIC(10, 3) DEFAULT 0;

ALTER TABLE material_check_detail
    ADD COLUMN IF NOT EXISTS reserved_quantity NUMERIC(10, 3) DEFAULT 0;

ALTER TABLE material_check_detail
    ADD COLUMN IF NOT EXISTS issued_quantity NUMERIC(10, 3) DEFAULT 0;

ALTER TABLE material_check_detail
    ADD COLUMN IF NOT EXISTS consumed_quantity NUMERIC(10, 3) DEFAULT 0;

WITH allocation_summary AS (
    SELECT
        ia.bom_id,
        COALESCE(SUM(CASE WHEN COALESCE(ia.status, 0) = 0 THEN COALESCE(ia.allocated_quantity, 0) ELSE 0 END), 0) AS available_quantity
    FROM inbound_allocation ia
    WHERE ia.bom_id IS NOT NULL
    GROUP BY ia.bom_id
),
part_reservation_summary AS (
    SELECT
        r.mold_id,
        r.part_id,
        r.material_id,
        COALESCE(SUM(GREATEST(COALESCE(r.reserved_quantity, 0) - COALESCE(r.released_quantity, 0), 0)), 0) AS reserved_quantity
    FROM work_order_material_reservation r
    WHERE COALESCE(r.is_deleted, 0) = 0
      AND COALESCE(r.reservation_status, 0) = 0
      AND r.mold_id IS NOT NULL
      AND r.part_id IS NOT NULL
    GROUP BY r.mold_id, r.part_id, r.material_id
),
mold_reservation_summary AS (
    SELECT
        r.mold_id,
        r.material_id,
        COALESCE(SUM(GREATEST(COALESCE(r.reserved_quantity, 0) - COALESCE(r.released_quantity, 0), 0)), 0) AS reserved_quantity
    FROM work_order_material_reservation r
    WHERE COALESCE(r.is_deleted, 0) = 0
      AND COALESCE(r.reservation_status, 0) = 0
      AND r.mold_id IS NOT NULL
      AND r.part_id IS NULL
    GROUP BY r.mold_id, r.material_id
),
bom_snapshot AS (
    SELECT
        b.id AS bom_id,
        COALESCE(m.stock_quantity, 0) AS stock_quantity,
        GREATEST(
            COALESCE(b.quantity, 0) - GREATEST(
                COALESCE(allocation_summary.available_quantity, 0)
                - CASE
                    WHEN b.part_id IS NOT NULL THEN COALESCE(part_reservation_summary.reserved_quantity, 0)
                    ELSE COALESCE(mold_reservation_summary.reserved_quantity, 0)
                  END,
                0
            ),
            0
        ) AS shortage_quantity
    FROM bom AS b
    INNER JOIN material AS m
        ON b.material_id = m.id
    LEFT JOIN allocation_summary
        ON allocation_summary.bom_id = b.id
    LEFT JOIN part_reservation_summary
        ON part_reservation_summary.mold_id = b.mold_id
       AND part_reservation_summary.part_id = b.part_id
       AND part_reservation_summary.material_id = b.material_id
    LEFT JOIN mold_reservation_summary
        ON mold_reservation_summary.mold_id = b.mold_id
       AND mold_reservation_summary.material_id = b.material_id
    WHERE COALESCE(b.is_deleted, 0) = 0
)
UPDATE bom AS b
SET
    stock_quantity = bom_snapshot.stock_quantity,
    shortage_quantity = bom_snapshot.shortage_quantity,
    updated_at = NOW()
FROM bom_snapshot
WHERE
    bom_snapshot.bom_id = b.id;
