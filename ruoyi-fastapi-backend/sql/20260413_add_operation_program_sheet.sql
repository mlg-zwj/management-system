ALTER TABLE public.operation
    ADD COLUMN IF NOT EXISTS requires_program_sheet SMALLINT DEFAULT 0,
    ADD COLUMN IF NOT EXISTS program_sheet_type VARCHAR(30),
    ADD COLUMN IF NOT EXISTS program_check_mode VARCHAR(30);

COMMENT ON COLUMN public.operation.requires_program_sheet IS '是否要求程序单（0否 1是）';
COMMENT ON COLUMN public.operation.program_sheet_type IS '程序单类型（nc_program / edm_program / wire_program / operation_sheet）';
COMMENT ON COLUMN public.operation.program_check_mode IS '程序单校验模式：by_requirement=按需求编码校验，by_operation_type=按工序类型校验';

UPDATE public.operation
SET
    operation_name = 'CNC开粗',
    workstation = COALESCE(workstation, 'CNC开粗工位'),
    equipment_code = COALESCE(equipment_code, 'EQ-UT-CNC-01'),
    requires_program_sheet = 1,
    program_sheet_type = 'nc_program',
    program_check_mode = 'by_requirement',
    description = '标准 CNC 开粗工序，要求 NC 程序单'
WHERE operation_no = 'OP-UT-004';

UPDATE public.operation
SET
    operation_name = 'CNC精铣',
    workstation = COALESCE(workstation, 'CNC精修工位'),
    equipment_code = COALESCE(equipment_code, 'EQ-UT-CNC-01'),
    requires_program_sheet = 1,
    program_sheet_type = 'nc_program',
    program_check_mode = 'by_requirement',
    description = '标准 CNC 精铣工序，要求 NC 程序单'
WHERE operation_no = 'OP-UT-005';

UPDATE public.operation
SET
    operation_name = '大水磨',
    workstation = COALESCE(workstation, '大水磨工位'),
    requires_program_sheet = 0,
    program_sheet_type = NULL,
    program_check_mode = NULL,
    description = '标准大水磨工序'
WHERE operation_no = 'OP-UT-006';

UPDATE public.operation
SET
    operation_name = '小磨床',
    workstation = COALESCE(workstation, '小磨床工位'),
    requires_program_sheet = 0,
    program_sheet_type = NULL,
    program_check_mode = NULL,
    description = '标准小磨床工序'
WHERE operation_no = 'OP-UT-007';

UPDATE public.operation
SET
    operation_name = '放电加工',
    workstation = COALESCE(workstation, '放电工位'),
    requires_program_sheet = 1,
    program_sheet_type = 'edm_program',
    program_check_mode = 'by_operation_type',
    description = '标准放电加工工序，要求程序单，按工序类型校验'
WHERE operation_no = 'OP-STD-009';

UPDATE public.operation
SET
    operation_name = '慢丝',
    workstation = COALESCE(workstation, '慢丝工位'),
    requires_program_sheet = 1,
    program_sheet_type = 'wire_program',
    program_check_mode = 'by_operation_type',
    description = '标准慢丝工序，要求程序单，按工序类型校验'
WHERE operation_no = 'OP-STD-006';

UPDATE public.operation
SET
    operation_name = '中丝',
    workstation = COALESCE(workstation, '中丝工位'),
    requires_program_sheet = 1,
    program_sheet_type = 'wire_program',
    program_check_mode = 'by_operation_type',
    description = '标准中丝工序，要求程序单，按工序类型校验'
WHERE operation_no = 'OP-STD-007';

UPDATE public.operation
SET
    operation_name = '快丝',
    workstation = COALESCE(workstation, '快丝工位'),
    requires_program_sheet = 1,
    program_sheet_type = 'wire_program',
    program_check_mode = 'by_operation_type',
    description = '标准快丝工序，要求程序单，按工序类型校验'
WHERE operation_no = 'OP-STD-008';

INSERT INTO public.operation (
    operation_no,
    operation_name,
    hours,
    price_per_hour,
    is_outsourceable,
    workstation,
    equipment_code,
    requires_program_sheet,
    program_sheet_type,
    program_check_mode,
    description,
    created_at,
    updated_at,
    is_deleted
)
SELECT
    seed.operation_no,
    seed.operation_name,
    seed.hours,
    seed.price_per_hour,
    seed.is_outsourceable,
    seed.workstation,
    seed.equipment_code,
    seed.requires_program_sheet,
    seed.program_sheet_type,
    seed.program_check_mode,
    seed.description,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP,
    0
FROM (
    VALUES
        ('OP-STD-001', 'CNC开粗', 4.00, 120.00, 0, 'CNC开粗工位', 'EQ-UT-CNC-01', 1, 'nc_program', 'by_requirement', '标准 CNC 开粗工序，要求 NC 程序单'),
        ('OP-STD-002', 'CNC精铣', 6.00, 150.00, 0, 'CNC精修工位', 'EQ-UT-CNC-01', 1, 'nc_program', 'by_requirement', '标准 CNC 精铣工序，要求 NC 程序单'),
        ('OP-STD-003', 'CNC钻孔', 2.50, 130.00, 0, 'CNC钻孔工位', 'EQ-UT-CNC-01', 1, 'nc_program', 'by_requirement', '标准 CNC 钻孔工序，要求 NC 程序单'),
        ('OP-STD-004', '大水磨', 3.00, 60.00, 0, '大水磨工位', NULL, 0, NULL, NULL, '标准大水磨工序'),
        ('OP-STD-005', '小磨床', 2.00, 55.00, 0, '小磨床工位', NULL, 0, NULL, NULL, '标准小磨床工序'),
        ('OP-STD-006', '慢丝', 5.00, 80.00, 1, '慢丝工位', NULL, 1, 'wire_program', 'by_operation_type', '标准慢丝工序，要求程序单，按工序类型校验'),
        ('OP-STD-007', '中丝', 4.00, 40.00, 1, '中丝工位', NULL, 1, 'wire_program', 'by_operation_type', '标准中丝工序，要求程序单，按工序类型校验'),
        ('OP-STD-008', '快丝', 3.00, 20.00, 1, '快丝工位', NULL, 1, 'wire_program', 'by_operation_type', '标准快丝工序，要求程序单，按工序类型校验'),
        ('OP-STD-009', '放电加工', 4.50, 110.00, 1, '放电工位', NULL, 1, 'edm_program', 'by_operation_type', '标准放电加工工序，要求程序单，按工序类型校验'),
        ('OP-STD-010', '钳工修配', 2.50, 65.00, 0, '钳工工位', NULL, 0, NULL, NULL, '标准钳工修配工序'),
        ('OP-STD-011', '装配', 3.50, 60.00, 0, '装配工位', NULL, 0, NULL, NULL, '标准装配工序')
) AS seed(
    operation_no,
    operation_name,
    hours,
    price_per_hour,
    is_outsourceable,
    workstation,
    equipment_code,
    requires_program_sheet,
    program_sheet_type,
    program_check_mode,
    description
)
WHERE NOT EXISTS (
    SELECT 1
    FROM public.operation current_op
    WHERE current_op.operation_no = seed.operation_no
);
