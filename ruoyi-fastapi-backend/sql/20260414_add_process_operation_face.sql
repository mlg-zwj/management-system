CREATE TABLE IF NOT EXISTS public.process_operation_face (
    id BIGSERIAL PRIMARY KEY,
    process_operation_id BIGINT NOT NULL,
    face_code VARCHAR(10) NOT NULL,
    face_name VARCHAR(50),
    sequence INTEGER DEFAULT 0,
    plan_hours NUMERIC(10, 2),
    reserve_hours NUMERIC(10, 2),
    requires_program_sheet SMALLINT DEFAULT 0,
    program_requirement_code VARCHAR(30),
    remark VARCHAR(500),
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    is_deleted SMALLINT DEFAULT 0
);

COMMENT ON TABLE public.process_operation_face IS '工艺工序面明细表';
COMMENT ON COLUMN public.process_operation_face.id IS 'ID';
COMMENT ON COLUMN public.process_operation_face.process_operation_id IS '工艺工序关联ID';
COMMENT ON COLUMN public.process_operation_face.face_code IS '面别编码';
COMMENT ON COLUMN public.process_operation_face.face_name IS '面别名称';
COMMENT ON COLUMN public.process_operation_face.sequence IS '排序';
COMMENT ON COLUMN public.process_operation_face.plan_hours IS '面工时(小时)';
COMMENT ON COLUMN public.process_operation_face.reserve_hours IS '面预留工时(小时)';
COMMENT ON COLUMN public.process_operation_face.requires_program_sheet IS '是否需要程序单（0否 1是）';
COMMENT ON COLUMN public.process_operation_face.program_requirement_code IS '程序单需求编码';
COMMENT ON COLUMN public.process_operation_face.remark IS '备注';
COMMENT ON COLUMN public.process_operation_face.created_at IS '创建时间';
COMMENT ON COLUMN public.process_operation_face.updated_at IS '更新时间';
COMMENT ON COLUMN public.process_operation_face.is_deleted IS '逻辑删除标记';

CREATE INDEX IF NOT EXISTS idx_process_operation_face_process_operation_id
    ON public.process_operation_face (process_operation_id);

CREATE UNIQUE INDEX IF NOT EXISTS uk_process_operation_face_unique_code
    ON public.process_operation_face (process_operation_id, face_code)
    WHERE COALESCE(is_deleted, 0) = 0;
