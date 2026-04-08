BEGIN;

CREATE TEMP TABLE tmp_import_part (
    project_no TEXT,
    project_name TEXT,
    mold_no TEXT,
    mold_name TEXT,
    part_no TEXT,
    part_name TEXT,
    category TEXT,
    hardness TEXT,
    dimension TEXT,
    length NUMERIC(10, 2),
    width NUMERIC(10, 2),
    height NUMERIC(10, 2),
    quantity INTEGER,
    process_no TEXT,
    process_name TEXT
) ON COMMIT DROP;

INSERT INTO tmp_import_part (
    project_no, project_name, mold_no, mold_name, part_no, part_name, category, hardness, dimension,
    length, width, height, quantity, process_no, process_name
)
VALUES
    ('M260040', 'M260040', 'M260040.P3', 'M260040.P3', 'M260040.P3-凹模-053', '凹模', '成型件', 'HRC56', '144x81x30', 144, 81, 30, 1, 'PR-M260040-P3-001', 'M260040.P3-凹模-053导入工艺'),
    ('M260040', 'M260040', 'M260040.P3', 'M260040.P3', 'M260040.P3-成型块-042', '成型块', '成型件', 'HRC51', '107x62x75', 107, 62, 75, 1, 'PR-M260040-P3-002', 'M260040.P3-成型块-042导入工艺'),
    ('M260040', 'M260040', 'M260040.P3', 'M260040.P3', 'M260040.P3-冲头-031', '冲头', '成型件', 'HRC60', '105x101x24', 105, 101, 24, 1, 'PR-M260040-P3-003', 'M260040.P3-冲头-031导入工艺'),
    ('M260040', 'M260040', 'M260040.P3', 'M260040.P3', 'M260040.P3-嵌件-016', '嵌件', '镶件', 'HRC57', '27x31x45', 27, 31, 45, 1, 'PR-M260040-P3-004', 'M260040.P3-嵌件-016导入工艺'),
    ('M260040', 'M260040', 'M260040.P3', 'M260040.P3', 'M260040.P3-凸模-055', '凸模', '成型件', 'HRC55', '81x123x51', 81, 123, 51, 1, 'PR-M260040-P3-005', 'M260040.P3-凸模-055导入工艺'),
    ('M260040', 'M260040', 'M260040.P3', 'M260040.P3', 'M260040.P3-脱料板-068', '脱料板', '模板', 'HRC44', '369x287x139', 369, 287, 139, 1, 'PR-M260040-P3-006', 'M260040.P3-脱料板-068导入工艺'),
    ('M260040', 'M260040', 'M260040.P3', 'M260040.P3', 'M260040.P3-斜导柱-056', '斜导柱', '滑动件', 'HRC51', '124x93x56', 124, 93, 56, 1, 'PR-M260040-P3-007', 'M260040.P3-斜导柱-056导入工艺'),
    ('M260040', 'M260040', 'M260040.P3', 'M260040.P3', 'M260040.P3-斜楔-027', '斜楔', '滑动件', 'HRC49', '113x100x72', 113, 100, 72, 1, 'PR-M260040-P3-008', 'M260040.P3-斜楔-027导入工艺'),
    ('M260040', 'M260040', 'M260040.P3', 'M260040.P3', 'M260040.P3-斜楔-038', '斜楔', '滑动件', 'HRC51', '122x106x32', 122, 106, 32, 1, 'PR-M260040-P3-009', 'M260040.P3-斜楔-038导入工艺'),
    ('M260040', 'M260040', 'M260040.P3', 'M260040.P3', 'M260040.P3-型腔-005', '型腔', '成型件', 'HRC55', '187x122x41', 187, 122, 41, 1, 'PR-M260040-P3-010', 'M260040.P3-型腔-005导入工艺');

CREATE TEMP TABLE tmp_import_operation (
    process_no TEXT,
    operation_no TEXT,
    sequence INTEGER,
    operation_name TEXT,
    hours NUMERIC(10, 2),
    equipment_code TEXT,
    workstation TEXT,
    source_reference TEXT
) ON COMMIT DROP;

INSERT INTO tmp_import_operation (
    process_no, operation_no, sequence, operation_name, hours, equipment_code, workstation, source_reference
)
VALUES
    ('PR-M260040-P3-001', 'OP-M260040-P3-001', 1, 'CNC开粗', 1.00, 'CNC01', 'CNC01', 'MO-75940'),
    ('PR-M260040-P3-001', 'OP-M260040-P3-002', 2, 'CNC精铣', 1.00, 'CNC01', 'CNC01', 'MO-75941'),
    ('PR-M260040-P3-001', 'OP-M260040-P3-003', 3, '大水磨', 1.00, 'M03', 'M03', 'MO-75943'),
    ('PR-M260040-P3-001', 'OP-M260040-P3-004', 4, '小磨床', 1.00, 'M10', 'M10', 'MO-75946'),

    ('PR-M260040-P3-002', 'OP-M260040-P3-005', 1, '小磨床', 2.00, 'M10', 'M10', 'MO-75876'),
    ('PR-M260040-P3-002', 'OP-M260040-P3-006', 2, '大水磨', 1.50, 'M03', 'M03', 'MO-75872'),
    ('PR-M260040-P3-002', 'OP-M260040-P3-007', 3, 'CNC精铣', 11.10, 'CNC03', 'CNC03', 'MO-75873'),
    ('PR-M260040-P3-002', 'OP-M260040-P3-008', 4, 'CNC开粗', 4.60, 'CNC01', 'CNC01', 'MO-75871'),

    ('PR-M260040-P3-003', 'OP-M260040-P3-009', 1, '小磨床', 1.80, 'M10', 'M10', 'MO-75799'),
    ('PR-M260040-P3-003', 'OP-M260040-P3-010', 2, '大水磨', 3.20, 'M03', 'M03', 'MO-75796'),
    ('PR-M260040-P3-003', 'OP-M260040-P3-011', 3, 'CNC开粗', 4.90, 'CNC01', 'CNC01', 'MO-75795'),
    ('PR-M260040-P3-003', 'OP-M260040-P3-012', 4, 'CNC精铣', 11.70, 'CNC03', 'CNC03', 'MO-75798'),

    ('PR-M260040-P3-004', 'OP-M260040-P3-013', 1, '小磨床', 0.90, 'M10', 'M10', 'MO-75703'),
    ('PR-M260040-P3-004', 'OP-M260040-P3-014', 2, 'CNC开粗', 4.60, 'CNC01', 'CNC01', 'MO-75696'),
    ('PR-M260040-P3-004', 'OP-M260040-P3-015', 3, '大水磨', 2.30, 'M03', 'M03', 'MO-75700'),
    ('PR-M260040-P3-004', 'OP-M260040-P3-016', 4, 'CNC精铣', 6.70, 'CNC03', 'CNC03', 'MO-75701'),

    ('PR-M260040-P3-005', 'OP-M260040-P3-017', 1, '小磨床', 2.50, 'M10', 'M10', 'MO-75961'),
    ('PR-M260040-P3-005', 'OP-M260040-P3-018', 2, '大水磨', 3.30, 'M03', 'M03', 'MO-75959'),
    ('PR-M260040-P3-005', 'OP-M260040-P3-019', 3, 'CNC精铣', 5.10, 'CNC03', 'CNC03', 'MO-75957'),
    ('PR-M260040-P3-005', 'OP-M260040-P3-020', 4, 'CNC开粗', 2.40, 'CNC01', 'CNC01', 'MO-75956'),

    ('PR-M260040-P3-006', 'OP-M260040-P3-021', 1, '小磨床', 0.80, 'M10', 'M10', 'MO-76053'),
    ('PR-M260040-P3-006', 'OP-M260040-P3-022', 2, '大水磨', 3.20, 'M03', 'M03', 'MO-76052'),
    ('PR-M260040-P3-006', 'OP-M260040-P3-023', 3, 'CNC开粗', 5.10, 'CNC01', 'CNC01', 'MO-76048'),
    ('PR-M260040-P3-006', 'OP-M260040-P3-024', 4, 'CNC精铣', 7.40, 'CNC03', 'CNC03', 'MO-76050'),

    ('PR-M260040-P3-007', 'OP-M260040-P3-025', 1, '小磨床', 2.20, 'M10', 'M10', 'MO-75969'),
    ('PR-M260040-P3-007', 'OP-M260040-P3-026', 2, '大水磨', 3.20, 'M03', 'M03', 'MO-75968'),
    ('PR-M260040-P3-007', 'OP-M260040-P3-027', 3, 'CNC精铣', 11.20, 'CNC03', 'CNC03', 'MO-75966'),
    ('PR-M260040-P3-007', 'OP-M260040-P3-028', 4, 'CNC开粗', 7.20, 'CNC01', 'CNC01', 'MO-75964'),

    ('PR-M260040-P3-008', 'OP-M260040-P3-029', 1, '小磨床', 2.80, 'M10', 'M10', 'MO-75775'),
    ('PR-M260040-P3-008', 'OP-M260040-P3-030', 2, '大水磨', 2.60, 'M03', 'M03', 'MO-75774'),
    ('PR-M260040-P3-008', 'OP-M260040-P3-031', 3, 'CNC精铣', 8.60, 'CNC03', 'CNC03', 'MO-75770'),
    ('PR-M260040-P3-008', 'OP-M260040-P3-032', 4, 'CNC开粗', 2.50, 'CNC01', 'CNC01', 'MO-75769'),

    ('PR-M260040-P3-009', 'OP-M260040-P3-033', 1, '小磨床', 2.80, 'M10', 'M10', 'MO-75847'),
    ('PR-M260040-P3-009', 'OP-M260040-P3-034', 2, 'CNC开粗', 5.10, 'CNC01', 'CNC01', 'MO-75844'),
    ('PR-M260040-P3-009', 'OP-M260040-P3-035', 3, '大水磨', 2.70, 'M03', 'M03', 'MO-75846'),
    ('PR-M260040-P3-009', 'OP-M260040-P3-036', 4, 'CNC精铣', 5.90, 'CNC03', 'CNC03', 'MO-75845'),

    ('PR-M260040-P3-010', 'OP-M260040-P3-037', 1, '小磨床', 1.20, 'M10', 'M10', 'MO-75626'),
    ('PR-M260040-P3-010', 'OP-M260040-P3-038', 2, 'CNC开粗', 1.00, 'CNC01', 'CNC01', 'MO-75622'),
    ('PR-M260040-P3-010', 'OP-M260040-P3-039', 3, '大水磨', 2.40, 'M03', 'M03', 'MO-75628'),
    ('PR-M260040-P3-010', 'OP-M260040-P3-040', 4, 'CNC精铣', 4.60, 'CNC03', 'CNC03', 'MO-75623');

INSERT INTO project (
    project_no, project_name, project_type, status, is_outsourcing, created_by, created_at, updated_at, is_deleted, remark
)
SELECT
    'M260040',
    'M260040',
    1,
    2,
    0,
    920101,
    NOW(),
    NOW(),
    0,
    'Imported from remote operationplan/operationplanresource'
WHERE NOT EXISTS (
    SELECT 1 FROM project WHERE project_no = 'M260040'
);

UPDATE project
SET
    project_name = 'M260040',
    project_type = 1,
    status = 2,
    is_outsourcing = 0,
    updated_at = NOW(),
    remark = 'Imported from remote operationplan/operationplanresource',
    is_deleted = 0
WHERE project_no = 'M260040';

INSERT INTO mold (
    mold_no, mold_name, project_id, project_no, quantity, completed_quantity, material_complete, part_complete,
    status, priority, trial_status, trial_count, created_by, created_at, updated_at, is_deleted, description
)
SELECT
    'M260040.P3',
    'M260040.P3',
    p.id,
    p.project_no,
    1,
    0,
    0,
    0,
    'machining',
    0,
    0,
    0,
    920101,
    NOW(),
    NOW(),
    0,
    'Imported from remote operationplan/operationplanresource'
FROM project p
WHERE p.project_no = 'M260040'
  AND NOT EXISTS (
      SELECT 1 FROM mold WHERE mold_no = 'M260040.P3'
  );

UPDATE mold m
SET
    mold_name = 'M260040.P3',
    project_id = p.id,
    project_no = p.project_no,
    quantity = 1,
    completed_quantity = 0,
    material_complete = 0,
    part_complete = 0,
    status = 'machining',
    priority = 0,
    trial_status = 0,
    trial_count = 0,
    updated_at = NOW(),
    is_deleted = 0,
    description = 'Imported from remote operationplan/operationplanresource'
FROM project p
WHERE m.mold_no = 'M260040.P3'
  AND p.project_no = 'M260040';

INSERT INTO process (
    process_no, process_name, is_standard, version, total_hours, description, created_at, updated_at, is_deleted
)
SELECT
    p.process_no,
    p.process_name,
    0,
    'V1.0',
    COALESCE(SUM(o.hours), 0),
    'Imported from remote operationplan/operationplanresource',
    NOW(),
    NOW(),
    0
FROM tmp_import_part p
LEFT JOIN tmp_import_operation o ON o.process_no = p.process_no
GROUP BY p.process_no, p.process_name
ON CONFLICT (process_no) DO UPDATE
SET
    process_name = EXCLUDED.process_name,
    total_hours = EXCLUDED.total_hours,
    description = EXCLUDED.description,
    updated_at = NOW(),
    is_deleted = 0;

INSERT INTO operation (
    operation_no, operation_name, process_id, hours, is_outsourceable, workstation, equipment_code,
    quality_std, description, created_at, updated_at, is_deleted, price_per_hour
)
SELECT
    src.operation_no,
    src.operation_name,
    p.id,
    src.hours,
    0,
    src.workstation,
    src.equipment_code,
    NULL,
    'Imported from remote operationplan ' || src.source_reference,
    NOW(),
    NOW(),
    0,
    NULL
FROM tmp_import_operation src
JOIN process p ON p.process_no = src.process_no
WHERE NOT EXISTS (
    SELECT 1 FROM operation o WHERE o.operation_no = src.operation_no
);

UPDATE operation o
SET
    operation_name = src.operation_name,
    process_id = p.id,
    hours = src.hours,
    is_outsourceable = 0,
    workstation = src.workstation,
    equipment_code = src.equipment_code,
    description = 'Imported from remote operationplan ' || src.source_reference,
    updated_at = NOW(),
    is_deleted = 0
FROM tmp_import_operation src
JOIN process p ON p.process_no = src.process_no
WHERE o.operation_no = src.operation_no;

DELETE FROM process_operation
WHERE process_id IN (
    SELECT id FROM process WHERE process_no LIKE 'PR-M260040-P3-%'
);

INSERT INTO process_operation (
    process_id, operation_id, sequence, hours, is_outsourceable, workstation, equipment_type_id,
    jigs_tools, quality_std, description, created_at, updated_at, is_deleted
)
SELECT
    p.id,
    o.id,
    src.sequence,
    src.hours,
    0,
    src.workstation,
    NULL,
    NULL,
    NULL,
    'Imported from remote operationplan ' || src.source_reference,
    NOW(),
    NOW(),
    0
FROM tmp_import_operation src
JOIN process p ON p.process_no = src.process_no
JOIN operation o ON o.operation_no = src.operation_no
ON CONFLICT (process_id, operation_id) DO UPDATE
SET
    sequence = EXCLUDED.sequence,
    hours = EXCLUDED.hours,
    workstation = EXCLUDED.workstation,
    description = EXCLUDED.description,
    updated_at = NOW(),
    is_deleted = 0;

INSERT INTO part (
    part_no, part_name, mold_id, process_id, process_name, category, material, weight, dimension,
    drawing_no, drawing_version, hardness, surface_treatment, created_at, updated_at, length, width, height,
    quantity, completed_quantity, status, is_deleted, created_by, updated_by, mold_no
)
SELECT
    src.part_no,
    src.part_name,
    m.id,
    p.id,
    p.process_name,
    src.category,
    NULL,
    NULL,
    src.dimension,
    NULL,
    NULL,
    src.hardness,
    NULL,
    NOW(),
    NOW(),
    src.length,
    src.width,
    src.height,
    src.quantity,
    0,
    'pending',
    0,
    920101,
    920101,
    m.mold_no
FROM tmp_import_part src
JOIN mold m ON m.mold_no = src.mold_no
JOIN process p ON p.process_no = src.process_no
ON CONFLICT (part_no) DO UPDATE
SET
    part_name = EXCLUDED.part_name,
    mold_id = EXCLUDED.mold_id,
    process_id = EXCLUDED.process_id,
    process_name = EXCLUDED.process_name,
    category = EXCLUDED.category,
    dimension = EXCLUDED.dimension,
    hardness = EXCLUDED.hardness,
    length = EXCLUDED.length,
    width = EXCLUDED.width,
    height = EXCLUDED.height,
    quantity = EXCLUDED.quantity,
    status = EXCLUDED.status,
    mold_no = EXCLUDED.mold_no,
    updated_at = NOW(),
    is_deleted = 0;

COMMIT;
