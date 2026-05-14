-- Normalize contract/project/mold numbering for the current database.
-- Verified target database: 192.168.3.178:5432/postgres
--
-- Business rule:
--   Contract: system placeholder number only.
--   Project:  M250237, M250238, M250239, M250240
--   Mold:     <project_no>-P<sequence>, for example M250238-P1, M250238-P2
--
-- Existing rows before this script:
--   contract 920801: H250238
--   project  920901: M250238
--   project  920914: M250239
--   project  M250238-P01..M250238-P15 were generated in the wrong layer and are deleted here.

BEGIN;

-- 1. Give the contract a system placeholder number.
UPDATE public.contract
SET
    contract_no = 'HT2025-0001',
    contract_name = '冰箱门板模具项目总合同',
    updated_at = CURRENT_TIMESTAMP,
    remark = COALESCE(NULLIF(remark, ''), '系统占位合同编号；业务项目编号以 M250237-M250240 为准')
WHERE id = 920801
  AND COALESCE(is_deleted, 0) = 0;

-- 2. Attach existing target projects to the normalized contract and naming scheme.
UPDATE public.project
SET
    contract_id = 920801,
    contract_no = 'HT2025-0001',
    project_name = CASE project_no
        WHEN 'M250237' THEN '冰箱门板模具项目-M250237'
        WHEN 'M250238' THEN '冰箱门板模具项目-M250238'
        WHEN 'M250239' THEN '冰箱门板模具项目-M250239'
        WHEN 'M250240' THEN '冰箱门板模具项目-M250240'
        ELSE project_name
    END,
    project_type = 3,
    status = 2,
    updated_by = 920101,
    updated_at = CURRENT_TIMESTAMP,
    remark = COALESCE(NULLIF(remark, ''), '合同下项目主号；模具编号使用 项目号-P序号')
WHERE project_no IN ('M250237', 'M250238', 'M250239', 'M250240')
  AND COALESCE(is_deleted, 0) = 0;

-- 3. Insert missing target projects.
WITH desired_projects(project_no, project_name, start_date, end_date, remark) AS (
    VALUES
        ('M250237', '冰箱门板模具项目-M250237', TIMESTAMP '2026-04-01 00:00:00', TIMESTAMP '2026-05-12 00:00:00', '合同下项目主号；模具编号使用 M250237-P序号'),
        ('M250238', '冰箱门板模具项目-M250238', TIMESTAMP '2026-04-02 00:00:00', TIMESTAMP '2026-05-15 00:00:00', '合同下项目主号；模具编号使用 M250238-P序号'),
        ('M250239', '冰箱门板模具项目-M250239', TIMESTAMP '2026-04-03 00:00:00', TIMESTAMP '2026-05-18 00:00:00', '合同下项目主号；模具编号使用 M250239-P序号'),
        ('M250240', '冰箱门板模具项目-M250240', TIMESTAMP '2026-04-04 00:00:00', TIMESTAMP '2026-05-20 00:00:00', '合同下项目主号；模具编号使用 M250240-P序号')
)
INSERT INTO public.project (
    project_no,
    project_name,
    project_type,
    contract_id,
    contract_no,
    is_outsourcing,
    outsource_type,
    status,
    start_date,
    end_date,
    production_end_date,
    actual_end_date,
    created_by,
    created_at,
    updated_by,
    updated_at,
    remark,
    is_deleted,
    actual_start_date
)
SELECT
    d.project_no,
    d.project_name,
    3,
    920801,
    'HT2025-0001',
    0,
    NULL,
    2,
    d.start_date,
    d.end_date,
    NULL,
    NULL,
    920101,
    CURRENT_TIMESTAMP,
    920101,
    CURRENT_TIMESTAMP,
    d.remark,
    0,
    d.start_date
FROM desired_projects d
WHERE NOT EXISTS (
    SELECT 1
    FROM public.project p
    WHERE p.project_no = d.project_no
      AND COALESCE(p.is_deleted, 0) = 0
);

-- 4. Hard delete rows that used mold-style numbers as project numbers.
DELETE FROM public.project
WHERE project_no ~ '^M250238-P(0?[1-9]|1[0-5])$'
  AND COALESCE(is_deleted, 0) = 0;

-- 5. Create or repair mold rows. Existing M250238-P4/P7 are kept and relinked.
WITH desired_molds(mold_no, project_no, mold_name, status, planned_start_time, planned_end_time) AS (
    VALUES
        ('M250237-P1', 'M250237', 'M250237-P1', 'designing', TIMESTAMP '2026-04-01 00:00:00', TIMESTAMP '2026-04-18 00:00:00'),
        ('M250237-P2', 'M250237', 'M250237-P2', 'machining', TIMESTAMP '2026-04-03 00:00:00', TIMESTAMP '2026-04-22 00:00:00'),
        ('M250237-P3', 'M250237', 'M250237-P3', 'designing', TIMESTAMP '2026-04-05 00:00:00', TIMESTAMP '2026-04-26 00:00:00'),
        ('M250238-P1', 'M250238', 'M250238-P1', 'designing', TIMESTAMP '2026-04-02 00:00:00', TIMESTAMP '2026-04-18 00:00:00'),
        ('M250238-P2', 'M250238', 'M250238-P2', 'machining', TIMESTAMP '2026-04-04 00:00:00', TIMESTAMP '2026-04-22 00:00:00'),
        ('M250238-P3', 'M250238', 'M250238-P3', 'designing', TIMESTAMP '2026-04-06 00:00:00', TIMESTAMP '2026-04-26 00:00:00'),
        ('M250238-P4', 'M250238', 'M250238-P4', 'machining', TIMESTAMP '2026-04-08 00:00:00', TIMESTAMP '2026-04-30 00:00:00'),
        ('M250238-P5', 'M250238', 'M250238-P5', 'designing', TIMESTAMP '2026-04-10 00:00:00', TIMESTAMP '2026-05-04 00:00:00'),
        ('M250238-P6', 'M250238', 'M250238-P6', 'machining', TIMESTAMP '2026-04-12 00:00:00', TIMESTAMP '2026-05-08 00:00:00'),
        ('M250238-P7', 'M250238', 'M250238-P7', 'designing', TIMESTAMP '2026-04-14 00:00:00', TIMESTAMP '2026-05-12 00:00:00'),
        ('M250239-P1', 'M250239', 'M250239-P1', 'designing', TIMESTAMP '2026-04-03 00:00:00', TIMESTAMP '2026-04-20 00:00:00'),
        ('M250239-P2', 'M250239', 'M250239-P2', 'machining', TIMESTAMP '2026-04-05 00:00:00', TIMESTAMP '2026-04-24 00:00:00'),
        ('M250239-P3', 'M250239', 'M250239-P3', 'designing', TIMESTAMP '2026-04-07 00:00:00', TIMESTAMP '2026-04-28 00:00:00'),
        ('M250240-P1', 'M250240', 'M250240-P1', 'designing', TIMESTAMP '2026-04-04 00:00:00', TIMESTAMP '2026-04-22 00:00:00'),
        ('M250240-P2', 'M250240', 'M250240-P2', 'machining', TIMESTAMP '2026-04-06 00:00:00', TIMESTAMP '2026-04-26 00:00:00')
),
active_projects AS (
    SELECT id, project_no
    FROM public.project
    WHERE project_no IN ('M250237', 'M250238', 'M250239', 'M250240')
      AND COALESCE(is_deleted, 0) = 0
),
repaired AS (
    UPDATE public.mold m
    SET
        mold_name = d.mold_name,
        project_id = p.id,
        project_no = d.project_no,
        mold_type = '模具改模',
        status = COALESCE(m.status, d.status),
        planned_start_time = COALESCE(m.planned_start_time, d.planned_start_time),
        planned_end_time = COALESCE(m.planned_end_time, d.planned_end_time),
        updated_at = CURRENT_TIMESTAMP,
        updated_by = 920101,
        is_deleted = 0
    FROM desired_molds d
    JOIN active_projects p ON p.project_no = d.project_no
    WHERE m.mold_no = d.mold_no
    RETURNING m.mold_no
)
INSERT INTO public.mold (
    mold_no,
    mold_name,
    project_id,
    mold_type,
    cavity_num,
    material,
    weight,
    dimension,
    drawing_no,
    drawing_version,
    quantity,
    completed_quantity,
    material_complete,
    part_complete,
    status,
    planned_start_time,
    planned_end_time,
    priority,
    assembly_status,
    is_complete,
    is_outsourced,
    description,
    created_at,
    updated_at,
    is_deleted,
    created_by,
    updated_by,
    project_no,
    trial_status,
    trial_count,
    actual_start_time
)
SELECT
    d.mold_no,
    d.mold_name,
    p.id,
    '模具改模',
    1,
    NULL,
    NULL,
    NULL,
    d.mold_no,
    'A',
    1,
    0,
    0,
    0,
    d.status,
    d.planned_start_time,
    d.planned_end_time,
    2,
    0,
    0,
    0,
    '按项目/模具编号规则补充的示例模具数据',
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP,
    0,
    920101,
    920101,
    d.project_no,
    0,
    0,
    d.planned_start_time
FROM desired_molds d
JOIN active_projects p ON p.project_no = d.project_no
WHERE NOT EXISTS (
    SELECT 1
    FROM public.mold m
    WHERE m.mold_no = d.mold_no
);

COMMIT;
