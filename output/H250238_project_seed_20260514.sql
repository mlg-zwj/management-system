-- H250238 project seed data
-- Target table: public.project
-- Notes:
-- 1. This script inserts 15 project-management rows under contract_no = 'H250238'.
-- 2. It does not specify project.id, so the database sequence will assign IDs.
-- 3. Based on the live database check on 2026-05-14:
--    public.contract has H250238 with id = 920801.
--    public.project has existing H250238 project M250238 with project_type = 3, status = 2, created_by = 920101.
-- 4. It skips rows whose project_no already exists, so it is safe to run more than once.

BEGIN;

WITH context AS (
    SELECT
        920801::bigint AS contract_id,
        COALESCE(
            (
                SELECT p.created_by
                FROM public.project p
                WHERE p.contract_no = 'H250238'
                  AND COALESCE(p.is_deleted, 0) = 0
                ORDER BY p.id DESC
                LIMIT 1
            ),
            1
        ) AS operator_id
),
seed_data (
    project_no,
    project_name,
    project_type,
    is_outsourcing,
    outsource_type,
    status,
    start_date,
    end_date,
    actual_start_date,
    production_end_date,
    actual_end_date,
    remark
) AS (
    VALUES
        ('M250238-P1', '冰箱门板左门外板改模项目', 3, 0, NULL, 2, TIMESTAMP '2026-04-03 00:00:00', TIMESTAMP '2026-04-18 00:00:00', TIMESTAMP '2026-04-03 08:30:00', NULL, NULL, 'H250238扩展数据：左门外板结构调整'),
        ('M250238-P2', '冰箱门板右门外板改模项目', 3, 0, NULL, 2, TIMESTAMP '2026-04-04 00:00:00', TIMESTAMP '2026-04-20 00:00:00', TIMESTAMP '2026-04-04 08:30:00', NULL, NULL, 'H250238扩展数据：右门外板结构调整'),
        ('M250238-P3', '冰箱门板内胆加强筋改模项目', 3, 0, NULL, 2, TIMESTAMP '2026-04-05 00:00:00', TIMESTAMP '2026-04-22 00:00:00', TIMESTAMP '2026-04-05 08:30:00', NULL, NULL, 'H250238扩展数据：内胆加强筋优化'),
        ('M250238-P4', '冰箱门板把手位改模项目', 3, 0, NULL, 2, TIMESTAMP '2026-04-06 00:00:00', TIMESTAMP '2026-04-24 00:00:00', TIMESTAMP '2026-04-06 08:30:00', NULL, NULL, 'H250238扩展数据：把手安装位改模'),
        ('M250238-P5', '冰箱门板铰链位改模项目', 3, 0, NULL, 2, TIMESTAMP '2026-04-07 00:00:00', TIMESTAMP '2026-04-25 00:00:00', TIMESTAMP '2026-04-07 08:30:00', NULL, NULL, 'H250238扩展数据：铰链安装位改模'),
        ('M250238-P6', '冰箱门板密封槽改模项目', 3, 0, NULL, 2, TIMESTAMP '2026-04-08 00:00:00', TIMESTAMP '2026-04-27 00:00:00', TIMESTAMP '2026-04-08 08:30:00', NULL, NULL, 'H250238扩展数据：密封槽尺寸优化'),
        ('M250238-P7', '冰箱门板装饰条位改模项目', 3, 0, NULL, 2, TIMESTAMP '2026-04-09 00:00:00', TIMESTAMP '2026-04-29 00:00:00', TIMESTAMP '2026-04-09 08:30:00', NULL, NULL, 'H250238扩展数据：装饰条卡扣位调整'),
        ('M250238-P8', '冰箱门板排气孔改模项目', 3, 0, NULL, 2, TIMESTAMP '2026-04-10 00:00:00', TIMESTAMP '2026-05-01 00:00:00', TIMESTAMP '2026-04-10 08:30:00', NULL, NULL, 'H250238扩展数据：排气孔位置调整'),
        ('M250238-P9', '冰箱门板注塑浇口优化项目', 3, 0, NULL, 2, TIMESTAMP '2026-04-11 00:00:00', TIMESTAMP '2026-05-03 00:00:00', TIMESTAMP '2026-04-11 08:30:00', NULL, NULL, 'H250238扩展数据：浇口方案优化'),
        ('M250238-P10', '冰箱门板顶出机构优化项目', 3, 0, NULL, 2, TIMESTAMP '2026-04-12 00:00:00', TIMESTAMP '2026-05-05 00:00:00', TIMESTAMP '2026-04-12 08:30:00', NULL, NULL, 'H250238扩展数据：顶出机构优化'),
        ('M250238-P11', '冰箱门板冷却水路优化项目', 3, 0, NULL, 2, TIMESTAMP '2026-04-13 00:00:00', TIMESTAMP '2026-05-07 00:00:00', TIMESTAMP '2026-04-13 08:30:00', NULL, NULL, 'H250238扩展数据：冷却水路优化'),
        ('M250238-P12', '冰箱门板外观面抛光修整项目', 3, 1, 'normal', 2, TIMESTAMP '2026-04-14 00:00:00', TIMESTAMP '2026-05-09 00:00:00', TIMESTAMP '2026-04-14 08:30:00', NULL, NULL, 'H250238扩展数据：外观面抛光委外'),
        ('M250238-P13', '冰箱门板纹理面修整项目', 3, 1, 'normal', 1, TIMESTAMP '2026-04-15 00:00:00', TIMESTAMP '2026-05-11 00:00:00', NULL, NULL, NULL, 'H250238扩展数据：纹理面修整待启动'),
        ('M250238-P14', '冰箱门板试模验证改模项目', 3, 0, NULL, 1, TIMESTAMP '2026-04-16 00:00:00', TIMESTAMP '2026-05-13 00:00:00', NULL, NULL, NULL, 'H250238扩展数据：试模验证待启动'),
        ('M250238-P15', '冰箱门板交样准备改模项目', 3, 0, NULL, 1, TIMESTAMP '2026-04-17 00:00:00', TIMESTAMP '2026-05-15 00:00:00', NULL, NULL, NULL, 'H250238扩展数据：交样准备待启动')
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
    s.project_no,
    s.project_name,
    s.project_type,
    c.contract_id,
    'H250238',
    s.is_outsourcing,
    s.outsource_type,
    s.status,
    s.start_date,
    s.end_date,
    s.production_end_date::timestamp,
    s.actual_end_date::timestamp,
    c.operator_id,
    CURRENT_TIMESTAMP,
    c.operator_id,
    CURRENT_TIMESTAMP,
    s.remark,
    0,
    s.actual_start_date
FROM seed_data s
CROSS JOIN context c
WHERE NOT EXISTS (
    SELECT 1
    FROM public.project p
    WHERE p.project_no = s.project_no
       OR regexp_replace(p.project_no, '-P0+([0-9]+)$', '-P\1') = s.project_no
);

COMMIT;
