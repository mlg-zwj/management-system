-- 第四阶段：工单物料预占、追溯与回滚
-- 1) 新增工单物料预占明细表
-- 2) 支持按工单/物料快速追溯
-- 3) 支持取消/删除工单后的预占释放状态记录

CREATE TABLE IF NOT EXISTS public.work_order_material_reservation (
    id BIGSERIAL PRIMARY KEY,
    work_order_id BIGINT NOT NULL,
    order_no VARCHAR(50),
    project_no VARCHAR(50),
    mold_id BIGINT,
    mold_no VARCHAR(50),
    part_id BIGINT,
    part_no VARCHAR(50),
    material_id BIGINT NOT NULL,
    material_no VARCHAR(50),
    material_name VARCHAR(200),
    reserved_quantity NUMERIC(10, 3) NOT NULL DEFAULT 0,
    released_quantity NUMERIC(10, 3) DEFAULT 0,
    reservation_status SMALLINT NOT NULL DEFAULT 0,
    release_reason TEXT,
    released_at TIMESTAMP,
    released_by BIGINT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP,
    is_deleted SMALLINT DEFAULT 0,
    created_by BIGINT,
    updated_by BIGINT
);

COMMENT ON TABLE public.work_order_material_reservation IS '工单物料预占明细表';
COMMENT ON COLUMN public.work_order_material_reservation.work_order_id IS '工单ID';
COMMENT ON COLUMN public.work_order_material_reservation.order_no IS '工单编号';
COMMENT ON COLUMN public.work_order_material_reservation.project_no IS '项目号';
COMMENT ON COLUMN public.work_order_material_reservation.mold_id IS '模具ID';
COMMENT ON COLUMN public.work_order_material_reservation.mold_no IS '模具编号';
COMMENT ON COLUMN public.work_order_material_reservation.part_id IS '零件ID';
COMMENT ON COLUMN public.work_order_material_reservation.part_no IS '零件编号';
COMMENT ON COLUMN public.work_order_material_reservation.material_id IS '物料ID';
COMMENT ON COLUMN public.work_order_material_reservation.material_no IS '物料编号';
COMMENT ON COLUMN public.work_order_material_reservation.material_name IS '物料名称';
COMMENT ON COLUMN public.work_order_material_reservation.reserved_quantity IS '预占数量';
COMMENT ON COLUMN public.work_order_material_reservation.released_quantity IS '已释放数量';
COMMENT ON COLUMN public.work_order_material_reservation.reservation_status IS '预占状态：0-预占中，1-已释放';
COMMENT ON COLUMN public.work_order_material_reservation.release_reason IS '释放原因';
COMMENT ON COLUMN public.work_order_material_reservation.released_at IS '释放时间';
COMMENT ON COLUMN public.work_order_material_reservation.released_by IS '释放人';
COMMENT ON COLUMN public.work_order_material_reservation.created_at IS '创建时间';
COMMENT ON COLUMN public.work_order_material_reservation.updated_at IS '更新时间';
COMMENT ON COLUMN public.work_order_material_reservation.is_deleted IS '软删除标记';
COMMENT ON COLUMN public.work_order_material_reservation.created_by IS '创建人';
COMMENT ON COLUMN public.work_order_material_reservation.updated_by IS '更新人';

CREATE INDEX IF NOT EXISTS idx_womr_work_order_id
    ON public.work_order_material_reservation (work_order_id);

CREATE INDEX IF NOT EXISTS idx_womr_material_id
    ON public.work_order_material_reservation (material_id);

CREATE INDEX IF NOT EXISTS idx_womr_reservation_status
    ON public.work_order_material_reservation (reservation_status);

CREATE INDEX IF NOT EXISTS idx_womr_active_work_order
    ON public.work_order_material_reservation (work_order_id, reservation_status)
    WHERE is_deleted = 0;
