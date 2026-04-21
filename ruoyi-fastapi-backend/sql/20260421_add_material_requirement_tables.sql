CREATE TABLE IF NOT EXISTS public.material_requirement (
    id BIGSERIAL PRIMARY KEY,
    mold_id BIGINT NOT NULL,
    part_id BIGINT NULL,
    scope_type VARCHAR(30) NOT NULL,
    shared_group_code VARCHAR(50) NULL,
    source_type VARCHAR(50) NULL,
    source_job_id VARCHAR(50) NULL,
    source_subgraph_id VARCHAR(100) NULL,
    board_part_code VARCHAR(100) NULL,
    board_part_name VARCHAR(200) NULL,
    material_id BIGINT NULL,
    material_name VARCHAR(200) NULL,
    material_specification VARCHAR(200) NULL,
    length NUMERIC(10, 3) NULL,
    width NUMERIC(10, 3) NULL,
    height NUMERIC(10, 3) NULL,
    weight NUMERIC(10, 3) NULL,
    quantity NUMERIC(10, 3) NULL,
    remark TEXT NULL,
    created_by BIGINT NULL,
    created_at TIMESTAMP NULL DEFAULT NOW(),
    updated_by BIGINT NULL,
    updated_at TIMESTAMP NULL,
    is_deleted SMALLINT NULL DEFAULT 0
);

COMMENT ON TABLE public.material_requirement IS '物料需求主表';
COMMENT ON COLUMN public.material_requirement.scope_type IS '需求范围：part/shared_group/mold_common';
COMMENT ON COLUMN public.material_requirement.shared_group_code IS '共料组编码';
COMMENT ON COLUMN public.material_requirement.source_type IS '来源类型';
COMMENT ON COLUMN public.material_requirement.source_job_id IS '远端job_id';
COMMENT ON COLUMN public.material_requirement.source_subgraph_id IS '远端subgraph_id';
COMMENT ON COLUMN public.material_requirement.board_part_code IS '拼料板零件编号';
COMMENT ON COLUMN public.material_requirement.board_part_name IS '拼料板零件名称';

CREATE INDEX IF NOT EXISTS idx_material_requirement_mold_source
    ON public.material_requirement (mold_id, source_type, is_deleted);

CREATE INDEX IF NOT EXISTS idx_material_requirement_group
    ON public.material_requirement (shared_group_code, is_deleted);

CREATE TABLE IF NOT EXISTS public.material_requirement_part_link (
    id BIGSERIAL PRIMARY KEY,
    requirement_id BIGINT NOT NULL,
    part_id BIGINT NOT NULL,
    source_part_code VARCHAR(100) NULL,
    source_part_name VARCHAR(200) NULL,
    share_ratio NUMERIC(10, 4) NULL,
    required_quantity NUMERIC(10, 3) NULL,
    created_by BIGINT NULL,
    created_at TIMESTAMP NULL DEFAULT NOW(),
    updated_by BIGINT NULL,
    updated_at TIMESTAMP NULL,
    is_deleted SMALLINT NULL DEFAULT 0
);

COMMENT ON TABLE public.material_requirement_part_link IS '物料需求与零件关联表';
COMMENT ON COLUMN public.material_requirement_part_link.share_ratio IS '分摊比例';
COMMENT ON COLUMN public.material_requirement_part_link.required_quantity IS '该零件占用需求数量';

CREATE INDEX IF NOT EXISTS idx_material_requirement_part_link_req
    ON public.material_requirement_part_link (requirement_id, is_deleted);

CREATE INDEX IF NOT EXISTS idx_material_requirement_part_link_part
    ON public.material_requirement_part_link (part_id, is_deleted);
