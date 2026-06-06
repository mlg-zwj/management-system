-- Seed exception center source-type demo data for mold M250238-P4.
-- Re-runnable: it removes only EXSRC demo rows before inserting a fresh set.

BEGIN;

DELETE FROM public.production_exception_trace t
USING public.production_exception e
WHERE t.exception_id = e.id
  AND (
    e.related_doc_no LIKE 'EXSRC-%'
    OR e.work_id LIKE 'EXSRC-%'
    OR e.project_no = 'EXSRC-DEMO'
    OR (e.project_no = 'M250238' AND e.mold_no = 'M250238-P4' AND e.source = 'seed')
  );

DELETE FROM public.production_exception
WHERE related_doc_no LIKE 'EXSRC-%'
   OR work_id LIKE 'EXSRC-%'
   OR project_no = 'EXSRC-DEMO'
   OR (project_no = 'M250238' AND mold_no = 'M250238-P4' AND source = 'seed');

WITH part_pool (
    part_idx,
    part_id,
    part_no,
    part_name,
    material,
    dimension
) AS (
    VALUES
        (1,  923985::bigint, 'UP-02', 'Upper die seat', '45#', '760 x 715 x 37'),
        (2,  923984::bigint, 'UB-08', 'Upper spacer plate', '45#', '155.95 x 146.95 x 108'),
        (3,  923983::bigint, 'UB-07', 'Upper spacer plate', '45#', '155.95 x 148.95 x 108'),
        (4,  923982::bigint, 'UB-06', 'Upper spacer plate', '45#', '633 x 131 x 108'),
        (5,  923981::bigint, 'UB-05', 'Upper spacer plate', '45#', '618 x 150.515 x 108'),
        (6,  923980::bigint, 'UB-04', 'Upper spacer plate', '45#', '618 x 147 x 108'),
        (7,  923979::bigint, 'UB-03', 'Upper spacer plate', '45#', '155.95 x 148.95 x 108'),
        (8,  923978::bigint, 'UB-02', 'Upper spacer plate', '45#', '633 x 131 x 108'),
        (9,  923977::bigint, 'UB-01', 'Upper spacer plate', '45#', '155.95 x 146.95 x 108'),
        (10, 923976::bigint, 'U2-13', 'Upper spacer foot', '45#', '1130 x 280.998 x 50')
),
source_catalog (
    source_idx,
    type,
    source_type,
    source_module,
    related_doc_type,
    doc_prefix,
    object_type,
    owner_dept,
    owner_user,
    sub_status,
    need_repair,
    need_remold,
    need_plan,
    affected_resource,
    base_est_hours
) AS (
    VALUES
        (1,  '图纸/版本变更',  'design',       'design_order',       'design_change',          'DESIGN',  'drawing',      '设计',      'demo_designer',  'design_reviewing',       1, 1, 1, 'drawing package',      2.0),
        (2,  '采购延期',      'purchase',     'purchase_order',     'purchase_order',         'PO',      'purchase',     '采购',      'demo_buyer',     'supplier_following',     0, 0, 0, 'supplier delivery',    1.5),
        (3,  '物料短缺',      'material',     'material_plan',      'purchase_delivery_plan', 'PDP',     'material',     '仓库',      'demo_storeman',  'material_replenishing', 0, 0, 1, 'steel stock',          3.0),
        (4,  '五金件质量异常','hardware',     'hardware_inbound',   'purchase_order',         'HW',      'hardware',     '品质',      'demo_qc',        'quality_checking',       0, 0, 0, 'standard parts',       1.0),
        (5,  '到货短缺',      'warehouse',    'part_inventory',     'part_inventory',         'INV',     'inventory',    '仓库',      'demo_storeman',  'inventory_checking',    0, 0, 1, 'receiving dock',       2.5),
        (6,  '委外延期',      'outsourcing',  'outsource_order',    'outsource_order',        'OS',      'outsource',    '委外',      'demo_outsource', 'supplier_processing',   0, 0, 1, 'external processor',  4.0),
        (7,  '检验不合格',    'quality',      'quality_inspection', 'work_report',            'WR-QC',   'quality_item', '品质',      'demo_qc',        'quality_recheck',       1, 0, 1, 'inspection bench',     2.0),
        (8,  '机台故障',      'production',   'work_order',         'work_order',             'WO-PROD', 'machine',      '生产/排产', 'demo_planner',   'machine_repairing',     0, 0, 1, 'MC-M250238-P4',        5.0),
        (9,  '装配干涉',      'assembly',     'assembly_line',      'work_order',             'WO-ASM',  'assembly',     '装配',      'demo_assembler','assembly_reviewing',    1, 1, 1, 'assembly station',    3.5),
        (10, '试模异常',      'trial',        'trial_mold',         'work_report',            'WR-TRIAL','trial_mold',   '试模/项目', 'demo_pm',        'trial_reviewing',       1, 1, 1, 'trial press',         6.0),
        (11, '返修/报废',     'scrap_rework', 'work_report',        'work_report',            'WR-REWORK','part',        '生产/排产', 'demo_planner',   'rework_assessing',      1, 1, 1, 'rework station',      4.5),
        (12, '人工跟进',      'manual',       'manual_entry',       'exception_note',         'MANUAL',  'note',         '项目',      'demo_admin',    'manual_followup',       0, 0, 0, 'manual note',         0.5)
),
seed_rows AS (
    SELECT
        ((s.source_idx - 1) * 3 + v.variant_no) AS seq_no,
        s.type,
        CASE
            WHEN v.variant_no = 1 AND s.source_type IN ('warehouse', 'quality', 'production') THEN 'urgent'
            WHEN v.variant_no = 2 THEN 'important'
            ELSE 'normal'
        END AS level,
        CASE
            WHEN v.variant_no = 1 THEN 'open'
            WHEN v.variant_no = 2 THEN 'processing'
            ELSE 'closed'
        END AS status,
        s.source_type,
        s.source_module,
        s.related_doc_type,
        'EXSRC-M250238-P4-' || s.doc_prefix || '-' || lpad(v.variant_no::text, 2, '0') AS related_doc_no,
        CASE
            WHEN s.related_doc_type IN ('work_order', 'work_report') THEN
                'EXSRC-M250238-P4-WO-' || lpad(((s.source_idx - 1) * 3 + v.variant_no)::text, 3, '0')
            ELSE NULL
        END AS work_id,
        p.part_id,
        p.part_no,
        p.part_name,
        p.material,
        p.dimension,
        s.object_type,
        s.doc_prefix || '-' || p.part_no || '-' || v.variant_no AS object_no,
        CASE WHEN s.source_type = 'manual' THEN NULL ELSE v.variant_no::numeric END AS affected_qty,
        CASE WHEN s.source_type = 'manual' THEN NULL ELSE 'pcs' END AS unit,
        'M250238-P4-B' || lpad(((s.source_idx - 1) * 3 + v.variant_no)::text, 3, '0') AS batch_no,
        s.owner_dept,
        s.owner_user,
        CASE WHEN v.variant_no = 3 THEN 'closed' ELSE s.sub_status END AS sub_status,
        s.need_repair,
        s.need_remold,
        s.need_plan,
        s.affected_resource,
        s.source_type || ' exception for mold M250238-P4 part ' || p.part_no || ' (' || p.part_name || ', ' || p.dimension || ').' AS description,
        CASE
            WHEN v.variant_no = 2 THEN 'Processing follow-up has started.'
            WHEN v.variant_no = 3 THEN 'Closed after demo verification.'
            ELSE NULL
        END AS resolution,
        s.base_est_hours + (v.variant_no * 0.5) AS est_hours
    FROM source_catalog s
    CROSS JOIN generate_series(1, 3) AS v(variant_no)
    JOIN part_pool p
      ON p.part_idx = ((((s.source_idx - 1) * 3 + v.variant_no - 1) % 10) + 1)
),
inserted AS (
    INSERT INTO public.production_exception (
        type,
        level,
        affected_resource,
        description,
        est_hours,
        handle_type,
        status,
        handler,
        resolution,
        created_at,
        closed_at,
        source,
        lastmodified,
        work_id,
        part_id,
        work_order_id,
        project_no,
        mold_no,
        drawing_no,
        drawing_version,
        source_type,
        source_module,
        related_doc_type,
        related_doc_no,
        owner_dept,
        owner_user,
        sub_status,
        need_repair,
        need_remold,
        need_plan,
        repair_order_id,
        part_no,
        related_doc_id,
        related_doc_line_id,
        affected_qty,
        unit,
        batch_no,
        object_type,
        object_no
    )
    SELECT
        type,
        level,
        affected_resource,
        description,
        est_hours,
        'manual_followup',
        status,
        CASE WHEN status IN ('processing', 'closed') THEN owner_user ELSE NULL END,
        resolution,
        now() - (seq_no || ' hours')::interval,
        CASE WHEN status = 'closed' THEN now() - interval '10 minutes' ELSE NULL END,
        'seed',
        now() - (seq_no || ' minutes')::interval,
        work_id,
        part_no,
        NULL,
        'M250238',
        'M250238-P4',
        'M250238-P4-' || part_no,
        'A',
        source_type,
        source_module,
        related_doc_type,
        related_doc_no,
        owner_dept,
        owner_user,
        sub_status,
        need_repair,
        need_remold,
        need_plan,
        NULL,
        part_no,
        (250238000 + seq_no)::bigint,
        part_id,
        affected_qty,
        unit,
        batch_no,
        object_type,
        object_no
    FROM seed_rows
    RETURNING
        id,
        status,
        source_type,
        source_module,
        project_no,
        mold_no,
        part_no,
        related_doc_type,
        related_doc_no,
        related_doc_id,
        related_doc_line_id,
        affected_qty,
        unit,
        batch_no,
        object_type,
        object_no,
        owner_dept,
        owner_user,
        description,
        created_at
)
INSERT INTO public.production_exception_trace (
    exception_id,
    event_type,
    event_name,
    source_type,
    source_module,
    project_no,
    mold_no,
    part_no,
    related_doc_type,
    related_doc_no,
    related_doc_id,
    related_doc_line_id,
    affected_qty,
    unit,
    batch_no,
    object_type,
    object_no,
    before_status,
    after_status,
    before_sub_status,
    after_sub_status,
    owner_dept,
    owner_user,
    operator,
    content,
    evidence,
    created_at
)
SELECT
    id,
    'seed_report',
    'Seed exception report',
    source_type,
    source_module,
    project_no,
    mold_no,
    part_no,
    related_doc_type,
    related_doc_no,
    related_doc_id,
    related_doc_line_id,
    affected_qty,
    unit,
    batch_no,
    object_type,
    object_no,
    NULL,
    status,
    NULL,
    status,
    owner_dept,
    owner_user,
    'seed_sql',
    description,
    jsonb_build_object(
        'seedFile', '2026-06-05_seed_exception_center_source_demo.sql',
        'moldNo', mold_no,
        'partNo', part_no,
        'relatedDocNo', related_doc_no,
        'sourceType', source_type
    )::text,
    created_at
FROM inserted;

COMMIT;
