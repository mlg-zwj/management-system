-- 第一阶段：零件 JSON 导入准备脚本
-- 适用范围：
-- 1. 仅处理当前项目相关表：part、mold、operation
-- 2. 不预插零件和工艺路线，保留给 JSON 导入接口真实生成
-- 3. 脚本支持重复执行

BEGIN;

-- 1. 调整零件唯一性为“模具内唯一”
ALTER TABLE public.part DROP CONSTRAINT IF EXISTS part_part_no_key;

ALTER TABLE public.part
    ALTER COLUMN process_name TYPE varchar(200);

DROP INDEX IF EXISTS uk_part_mold_part_no;
CREATE UNIQUE INDEX uk_part_mold_part_no
    ON public.part ((COALESCE(mold_id, 0)), part_no);

-- 2. 准备 JSON 导入需要的标准工序
WITH seed(operation_no, operation_name, hours, is_outsourceable, workstation, description) AS (
    VALUES
        ('JSON-OP-ROUGH', 'CNC开粗', 0.00, 0, 'CNC开粗工位', 'JSON 导入补齐的标准工序'),
        ('JSON-OP-DRILL', 'CNC钻孔', 0.00, 0, 'CNC钻孔工位', 'JSON 导入补齐的标准工序'),
        ('JSON-OP-HEAT', '热处理', 0.00, 1, '热处理工位', 'JSON 导入补齐的标准工序'),
        ('JSON-OP-GRIND-S', '小磨床', 0.00, 0, '小磨床工位', 'JSON 导入补齐的标准工序'),
        ('JSON-OP-WIRE-M', '中丝', 0.00, 1, '中丝工位', 'JSON 导入补齐的标准工序'),
        ('JSON-OP-FINISH', 'CNC精铣', 0.00, 0, 'CNC精铣工位', 'JSON 导入补齐的标准工序'),
        ('JSON-OP-QC', '质检', 0.00, 0, '质检工位', 'JSON 导入补齐的标准工序')
),
updated AS (
    UPDATE public.operation op
    SET
        operation_no = seed.operation_no,
        hours = seed.hours,
        is_outsourceable = seed.is_outsourceable,
        workstation = seed.workstation,
        description = seed.description,
        is_deleted = 0,
        updated_at = now()
    FROM seed
    WHERE op.operation_name = seed.operation_name
    RETURNING op.operation_name
)
INSERT INTO public.operation (
    operation_no,
    operation_name,
    hours,
    is_outsourceable,
    workstation,
    description,
    created_at,
    updated_at,
    is_deleted
)
SELECT
    seed.operation_no,
    seed.operation_name,
    seed.hours,
    seed.is_outsourceable,
    seed.workstation,
    seed.description,
    now(),
    now(),
    0
FROM seed
WHERE NOT EXISTS (
    SELECT 1
    FROM public.operation op
    WHERE op.operation_name = seed.operation_name
);

-- 3. 准备 JSON 导入测试模具
INSERT INTO public.mold (
    mold_no,
    mold_name,
    quantity,
    status,
    priority,
    created_at,
    updated_at,
    is_deleted
)
VALUES (
    'M260040.P3',
    'M260040.P3 JSON导入测试模具',
    1,
    'pending',
    3,
    now(),
    now(),
    0
)
ON CONFLICT (mold_no) DO UPDATE
SET
    mold_name = EXCLUDED.mold_name,
    quantity = COALESCE(public.mold.quantity, EXCLUDED.quantity),
    status = COALESCE(public.mold.status, EXCLUDED.status),
    priority = COALESCE(public.mold.priority, EXCLUDED.priority),
    is_deleted = 0,
    updated_at = now();

COMMIT;
