-- 第二阶段：入库、批次、入库分配链路改造
-- 适用库：PostgreSQL

BEGIN;

ALTER TABLE public.material_inbound_detail
    ADD COLUMN IF NOT EXISTS material_requirement_id BIGINT,
    ADD COLUMN IF NOT EXISTS material_category VARCHAR(50),
    ADD COLUMN IF NOT EXISTS ownership_mode_snapshot VARCHAR(50),
    ADD COLUMN IF NOT EXISTS scope_type VARCHAR(30),
    ADD COLUMN IF NOT EXISTS shared_group_code VARCHAR(50),
    ADD COLUMN IF NOT EXISTS board_part_code VARCHAR(100),
    ADD COLUMN IF NOT EXISTS board_part_name VARCHAR(200),
    ADD COLUMN IF NOT EXISTS inventory_identity_key VARCHAR(300),
    ADD COLUMN IF NOT EXISTS length NUMERIC(10, 3),
    ADD COLUMN IF NOT EXISTS width NUMERIC(10, 3),
    ADD COLUMN IF NOT EXISTS height NUMERIC(10, 3),
    ADD COLUMN IF NOT EXISTS weight NUMERIC(10, 3),
    ADD COLUMN IF NOT EXISTS assigned_quantity NUMERIC(10, 3),
    ADD COLUMN IF NOT EXISTS unassigned_quantity NUMERIC(10, 3),
    ADD COLUMN IF NOT EXISTS assignment_status VARCHAR(50);

COMMENT ON COLUMN public.material_inbound_detail.material_requirement_id IS '钢料需求ID';
COMMENT ON COLUMN public.material_inbound_detail.material_category IS '物料分类快照';
COMMENT ON COLUMN public.material_inbound_detail.ownership_mode_snapshot IS '归属方式快照';
COMMENT ON COLUMN public.material_inbound_detail.scope_type IS '需求范围类型';
COMMENT ON COLUMN public.material_inbound_detail.shared_group_code IS '共料组编码';
COMMENT ON COLUMN public.material_inbound_detail.board_part_code IS '板件零件编码';
COMMENT ON COLUMN public.material_inbound_detail.board_part_name IS '板件零件名称';
COMMENT ON COLUMN public.material_inbound_detail.inventory_identity_key IS '库存识别键';
COMMENT ON COLUMN public.material_inbound_detail.length IS '长度(mm)';
COMMENT ON COLUMN public.material_inbound_detail.width IS '宽度(mm)';
COMMENT ON COLUMN public.material_inbound_detail.height IS '厚度/高度(mm)';
COMMENT ON COLUMN public.material_inbound_detail.weight IS '重量(kg)';
COMMENT ON COLUMN public.material_inbound_detail.assigned_quantity IS '已归属/已分配数量';
COMMENT ON COLUMN public.material_inbound_detail.unassigned_quantity IS '未分配数量';
COMMENT ON COLUMN public.material_inbound_detail.assignment_status IS '归属/分配状态';

ALTER TABLE public.material_batch
    ADD COLUMN IF NOT EXISTS inbound_detail_id BIGINT,
    ADD COLUMN IF NOT EXISTS material_requirement_id BIGINT,
    ADD COLUMN IF NOT EXISTS material_category VARCHAR(50),
    ADD COLUMN IF NOT EXISTS ownership_mode_snapshot VARCHAR(50),
    ADD COLUMN IF NOT EXISTS scope_type VARCHAR(30),
    ADD COLUMN IF NOT EXISTS shared_group_code VARCHAR(50),
    ADD COLUMN IF NOT EXISTS board_part_code VARCHAR(100),
    ADD COLUMN IF NOT EXISTS board_part_name VARCHAR(200),
    ADD COLUMN IF NOT EXISTS inventory_identity_key VARCHAR(300),
    ADD COLUMN IF NOT EXISTS length NUMERIC(10, 3),
    ADD COLUMN IF NOT EXISTS width NUMERIC(10, 3),
    ADD COLUMN IF NOT EXISTS height NUMERIC(10, 3),
    ADD COLUMN IF NOT EXISTS weight NUMERIC(10, 3),
    ADD COLUMN IF NOT EXISTS assigned_quantity NUMERIC(10, 3),
    ADD COLUMN IF NOT EXISTS unassigned_quantity NUMERIC(10, 3),
    ADD COLUMN IF NOT EXISTS assignment_status VARCHAR(50),
    ADD COLUMN IF NOT EXISTS mold_id BIGINT,
    ADD COLUMN IF NOT EXISTS mold_no VARCHAR(50),
    ADD COLUMN IF NOT EXISTS part_id BIGINT,
    ADD COLUMN IF NOT EXISTS part_name VARCHAR(100);

COMMENT ON COLUMN public.material_batch.inbound_detail_id IS '入库明细ID';
COMMENT ON COLUMN public.material_batch.material_requirement_id IS '钢料需求ID';
COMMENT ON COLUMN public.material_batch.material_category IS '物料分类快照';
COMMENT ON COLUMN public.material_batch.ownership_mode_snapshot IS '归属方式快照';
COMMENT ON COLUMN public.material_batch.scope_type IS '需求范围类型';
COMMENT ON COLUMN public.material_batch.shared_group_code IS '共料组编码';
COMMENT ON COLUMN public.material_batch.board_part_code IS '板件零件编码';
COMMENT ON COLUMN public.material_batch.board_part_name IS '板件零件名称';
COMMENT ON COLUMN public.material_batch.inventory_identity_key IS '库存识别键';
COMMENT ON COLUMN public.material_batch.length IS '长度(mm)';
COMMENT ON COLUMN public.material_batch.width IS '宽度(mm)';
COMMENT ON COLUMN public.material_batch.height IS '厚度/高度(mm)';
COMMENT ON COLUMN public.material_batch.weight IS '重量(kg)';
COMMENT ON COLUMN public.material_batch.assigned_quantity IS '已归属/已分配数量';
COMMENT ON COLUMN public.material_batch.unassigned_quantity IS '未分配数量';
COMMENT ON COLUMN public.material_batch.assignment_status IS '归属/分配状态';
COMMENT ON COLUMN public.material_batch.mold_id IS '模具ID快照';
COMMENT ON COLUMN public.material_batch.mold_no IS '模具编号快照';
COMMENT ON COLUMN public.material_batch.part_id IS '零件ID快照';
COMMENT ON COLUMN public.material_batch.part_name IS '零件名称快照';

ALTER TABLE public.inbound_allocation
    ADD COLUMN IF NOT EXISTS source_type VARCHAR(50),
    ADD COLUMN IF NOT EXISTS ownership_mode_snapshot VARCHAR(50),
    ADD COLUMN IF NOT EXISTS target_requirement_type VARCHAR(50),
    ADD COLUMN IF NOT EXISTS target_requirement_id BIGINT,
    ADD COLUMN IF NOT EXISTS material_requirement_id BIGINT;

COMMENT ON COLUMN public.inbound_allocation.source_type IS '来源类型：auto_direct_assign/manual_allocation';
COMMENT ON COLUMN public.inbound_allocation.ownership_mode_snapshot IS '归属方式快照';
COMMENT ON COLUMN public.inbound_allocation.target_requirement_type IS '目标需求类型：steel_requirement/bom_requirement';
COMMENT ON COLUMN public.inbound_allocation.target_requirement_id IS '目标需求ID';
COMMENT ON COLUMN public.inbound_allocation.material_requirement_id IS '钢料需求ID';

UPDATE public.material_inbound_detail AS d
SET material_category = COALESCE(NULLIF(d.material_category, ''), m.material_category),
    ownership_mode_snapshot = COALESCE(NULLIF(d.ownership_mode_snapshot, ''), m.ownership_mode)
FROM public.material AS m
WHERE d.material_id = m.id
  AND (
      d.material_category IS NULL OR btrim(d.material_category) = ''
      OR d.ownership_mode_snapshot IS NULL OR btrim(d.ownership_mode_snapshot) = ''
  );

UPDATE public.material_batch AS b
SET inbound_detail_id = COALESCE(b.inbound_detail_id, d.id),
    material_requirement_id = COALESCE(b.material_requirement_id, d.material_requirement_id),
    material_category = COALESCE(NULLIF(b.material_category, ''), d.material_category, m.material_category),
    ownership_mode_snapshot = COALESCE(NULLIF(b.ownership_mode_snapshot, ''), d.ownership_mode_snapshot, m.ownership_mode),
    scope_type = COALESCE(NULLIF(b.scope_type, ''), d.scope_type),
    shared_group_code = COALESCE(NULLIF(b.shared_group_code, ''), d.shared_group_code),
    board_part_code = COALESCE(NULLIF(b.board_part_code, ''), d.board_part_code),
    board_part_name = COALESCE(NULLIF(b.board_part_name, ''), d.board_part_name),
    inventory_identity_key = COALESCE(NULLIF(b.inventory_identity_key, ''), d.inventory_identity_key),
    length = COALESCE(b.length, d.length),
    width = COALESCE(b.width, d.width),
    height = COALESCE(b.height, d.height),
    weight = COALESCE(b.weight, d.weight),
    mold_id = COALESCE(b.mold_id, d.mold_id),
    mold_no = COALESCE(NULLIF(b.mold_no, ''), d.mold_no),
    part_id = COALESCE(b.part_id, d.part_id),
    part_name = COALESCE(NULLIF(b.part_name, ''), d.part_name)
FROM public.material_inbound_detail AS d
LEFT JOIN public.material AS m ON d.material_id = m.id
WHERE b.inbound_detail_id IS NULL
  AND b.inbound_id = d.inbound_id
  AND (
      b.batch_no = d.batch_no
      OR (
          b.material_id = d.material_id
          AND d.batch_no IS NULL
      )
  );

UPDATE public.inbound_allocation AS a
SET source_type = COALESCE(NULLIF(a.source_type, ''), 'manual_allocation'),
    ownership_mode_snapshot = COALESCE(NULLIF(a.ownership_mode_snapshot, ''), d.ownership_mode_snapshot),
    target_requirement_type = COALESCE(
        NULLIF(a.target_requirement_type, ''),
        CASE
            WHEN a.material_requirement_id IS NOT NULL THEN 'steel_requirement'
            WHEN a.bom_id IS NOT NULL THEN 'bom_requirement'
            ELSE NULL
        END
    ),
    target_requirement_id = COALESCE(
        a.target_requirement_id,
        CASE
            WHEN a.material_requirement_id IS NOT NULL THEN a.material_requirement_id
            WHEN a.bom_id IS NOT NULL THEN a.bom_id
            ELSE NULL
        END
    ),
    material_requirement_id = COALESCE(a.material_requirement_id, d.material_requirement_id)
FROM public.material_inbound_detail AS d
WHERE a.inbound_detail_id = d.id;

WITH allocation_sum AS (
    SELECT
        inbound_detail_id,
        COALESCE(SUM(allocated_quantity), 0) AS allocated_quantity
    FROM public.inbound_allocation
    GROUP BY inbound_detail_id
)
UPDATE public.material_inbound_detail AS d
SET assigned_quantity = CASE
        WHEN COALESCE(d.qualified_quantity, 0) > 0 AND COALESCE(d.ownership_mode_snapshot, '') = 'direct_assign'
            THEN COALESCE(d.qualified_quantity, 0)
        WHEN COALESCE(d.ownership_mode_snapshot, '') = 'direct_assign'
            THEN COALESCE(d.inbound_quantity, 0)
        ELSE LEAST(
            CASE
                WHEN COALESCE(d.qualified_quantity, 0) > 0 THEN COALESCE(d.qualified_quantity, 0)
                ELSE COALESCE(d.inbound_quantity, 0)
            END,
            COALESCE(s.allocated_quantity, 0)
        )
    END,
    unassigned_quantity = CASE
        WHEN COALESCE(d.ownership_mode_snapshot, '') = 'direct_assign' THEN 0
        ELSE GREATEST(
            CASE
                WHEN COALESCE(d.qualified_quantity, 0) > 0 THEN COALESCE(d.qualified_quantity, 0)
                ELSE COALESCE(d.inbound_quantity, 0)
            END
            - LEAST(
                CASE
                    WHEN COALESCE(d.qualified_quantity, 0) > 0 THEN COALESCE(d.qualified_quantity, 0)
                    ELSE COALESCE(d.inbound_quantity, 0)
                END,
                COALESCE(s.allocated_quantity, 0)
            ),
            0
        )
    END,
    assignment_status = CASE
        WHEN (
            CASE
                WHEN COALESCE(d.qualified_quantity, 0) > 0 THEN COALESCE(d.qualified_quantity, 0)
                ELSE COALESCE(d.inbound_quantity, 0)
            END
        ) <= 0 THEN 'pending_allocation'
        WHEN COALESCE(d.ownership_mode_snapshot, '') = 'direct_assign' THEN 'auto_assigned'
        WHEN COALESCE(s.allocated_quantity, 0) <= 0 THEN 'pending_allocation'
        WHEN COALESCE(s.allocated_quantity, 0) < (
            CASE
                WHEN COALESCE(d.qualified_quantity, 0) > 0 THEN COALESCE(d.qualified_quantity, 0)
                ELSE COALESCE(d.inbound_quantity, 0)
            END
        ) THEN 'partially_allocated'
        ELSE 'fully_allocated'
    END
FROM allocation_sum AS s
WHERE d.id = s.inbound_detail_id;

UPDATE public.material_inbound_detail
SET assigned_quantity = CASE
        WHEN COALESCE(ownership_mode_snapshot, '') = 'direct_assign'
            THEN CASE
                WHEN COALESCE(qualified_quantity, 0) > 0 THEN COALESCE(qualified_quantity, 0)
                ELSE COALESCE(inbound_quantity, 0)
            END
        ELSE COALESCE(assigned_quantity, 0)
    END,
    unassigned_quantity = CASE
        WHEN COALESCE(ownership_mode_snapshot, '') = 'direct_assign' THEN 0
        ELSE COALESCE(
            unassigned_quantity,
            CASE
                WHEN COALESCE(qualified_quantity, 0) > 0 THEN COALESCE(qualified_quantity, 0)
                ELSE COALESCE(inbound_quantity, 0)
            END
        )
    END,
    assignment_status = CASE
        WHEN COALESCE(ownership_mode_snapshot, '') = 'direct_assign' THEN 'auto_assigned'
        ELSE COALESCE(
            assignment_status,
            CASE
                WHEN (
                    CASE
                        WHEN COALESCE(qualified_quantity, 0) > 0 THEN COALESCE(qualified_quantity, 0)
                        ELSE COALESCE(inbound_quantity, 0)
                    END
                ) > 0 THEN 'pending_allocation'
                ELSE 'pending_allocation'
            END
        )
    END
WHERE assigned_quantity IS NULL
   OR unassigned_quantity IS NULL
   OR assignment_status IS NULL
   OR btrim(COALESCE(assignment_status, '')) = '';

UPDATE public.material_batch AS b
SET assigned_quantity = d.assigned_quantity,
    unassigned_quantity = d.unassigned_quantity,
    assignment_status = d.assignment_status,
    ownership_mode_snapshot = COALESCE(NULLIF(b.ownership_mode_snapshot, ''), d.ownership_mode_snapshot),
    material_requirement_id = COALESCE(b.material_requirement_id, d.material_requirement_id),
    material_category = COALESCE(NULLIF(b.material_category, ''), d.material_category),
    scope_type = COALESCE(NULLIF(b.scope_type, ''), d.scope_type),
    shared_group_code = COALESCE(NULLIF(b.shared_group_code, ''), d.shared_group_code),
    board_part_code = COALESCE(NULLIF(b.board_part_code, ''), d.board_part_code),
    board_part_name = COALESCE(NULLIF(b.board_part_name, ''), d.board_part_name),
    inventory_identity_key = COALESCE(NULLIF(b.inventory_identity_key, ''), d.inventory_identity_key),
    length = COALESCE(b.length, d.length),
    width = COALESCE(b.width, d.width),
    height = COALESCE(b.height, d.height),
    weight = COALESCE(b.weight, d.weight),
    mold_id = COALESCE(b.mold_id, d.mold_id),
    mold_no = COALESCE(NULLIF(b.mold_no, ''), d.mold_no),
    part_id = COALESCE(b.part_id, d.part_id),
    part_name = COALESCE(NULLIF(b.part_name, ''), d.part_name)
FROM public.material_inbound_detail AS d
WHERE b.inbound_detail_id = d.id;

UPDATE public.material_batch
SET assigned_quantity = CASE
        WHEN COALESCE(ownership_mode_snapshot, '') = 'direct_assign' THEN COALESCE(quantity, 0)
        ELSE COALESCE(assigned_quantity, 0)
    END,
    unassigned_quantity = CASE
        WHEN COALESCE(ownership_mode_snapshot, '') = 'direct_assign' THEN 0
        ELSE COALESCE(unassigned_quantity, COALESCE(quantity, 0))
    END,
    assignment_status = CASE
        WHEN COALESCE(ownership_mode_snapshot, '') = 'direct_assign' THEN 'auto_assigned'
        ELSE COALESCE(
            assignment_status,
            CASE WHEN COALESCE(quantity, 0) > 0 THEN 'pending_allocation' ELSE 'pending_allocation' END
        )
    END
WHERE assigned_quantity IS NULL
   OR unassigned_quantity IS NULL
   OR assignment_status IS NULL
   OR btrim(COALESCE(assignment_status, '')) = '';

COMMIT;
