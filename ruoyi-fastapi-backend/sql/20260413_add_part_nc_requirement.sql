CREATE TABLE IF NOT EXISTS public.part_nc_requirement (
    id BIGSERIAL PRIMARY KEY,
    part_id BIGINT NOT NULL,
    process_id BIGINT,
    operation_id BIGINT,
    requirement_type VARCHAR(30) NOT NULL DEFAULT 'nc_program',
    requirement_code VARCHAR(30) NOT NULL,
    required_flag SMALLINT DEFAULT 1,
    source_type VARCHAR(30) DEFAULT 'manual',
    source_code VARCHAR(50),
    source_value VARCHAR(100),
    remark VARCHAR(500),
    created_by BIGINT,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_by BIGINT,
    updated_at TIMESTAMP WITHOUT TIME ZONE,
    is_deleted SMALLINT DEFAULT 0
);

ALTER TABLE public.part_nc_requirement
    ADD COLUMN IF NOT EXISTS operation_id BIGINT;

COMMENT ON TABLE public.part_nc_requirement IS '零件程序单需求表';
COMMENT ON COLUMN public.part_nc_requirement.id IS '主键';
COMMENT ON COLUMN public.part_nc_requirement.part_id IS '零件ID';
COMMENT ON COLUMN public.part_nc_requirement.process_id IS '工艺ID';
COMMENT ON COLUMN public.part_nc_requirement.operation_id IS '工序ID';
COMMENT ON COLUMN public.part_nc_requirement.requirement_type IS '需求类型';
COMMENT ON COLUMN public.part_nc_requirement.requirement_code IS '需求编码';
COMMENT ON COLUMN public.part_nc_requirement.required_flag IS '是否必需（0否 1是）';
COMMENT ON COLUMN public.part_nc_requirement.source_type IS '来源类型（manual / subgraphs / quote_sheet）';
COMMENT ON COLUMN public.part_nc_requirement.source_code IS '来源字段编码';
COMMENT ON COLUMN public.part_nc_requirement.source_value IS '来源原始值';
COMMENT ON COLUMN public.part_nc_requirement.remark IS '备注';
COMMENT ON COLUMN public.part_nc_requirement.created_by IS '创建人';
COMMENT ON COLUMN public.part_nc_requirement.created_at IS '创建时间';
COMMENT ON COLUMN public.part_nc_requirement.updated_by IS '更新人';
COMMENT ON COLUMN public.part_nc_requirement.updated_at IS '更新时间';
COMMENT ON COLUMN public.part_nc_requirement.is_deleted IS '软删除标记';

CREATE UNIQUE INDEX IF NOT EXISTS uk_part_nc_requirement_unique
    ON public.part_nc_requirement (part_id, operation_id, requirement_type, requirement_code, source_type)
    WHERE is_deleted = 0;

CREATE INDEX IF NOT EXISTS idx_part_nc_requirement_part
    ON public.part_nc_requirement (part_id, is_deleted);

CREATE INDEX IF NOT EXISTS idx_part_nc_requirement_process
    ON public.part_nc_requirement (process_id, is_deleted);

CREATE INDEX IF NOT EXISTS idx_part_nc_requirement_operation
    ON public.part_nc_requirement (operation_id, is_deleted);
