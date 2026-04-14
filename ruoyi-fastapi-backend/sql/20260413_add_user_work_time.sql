CREATE TABLE IF NOT EXISTS public.user_work_time (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL,
    work_date DATE NOT NULL,
    end_date DATE,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    shift_type VARCHAR(50),
    status CHAR(1) DEFAULT '0',
    remark VARCHAR(500),
    created_by BIGINT,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_by BIGINT,
    updated_at TIMESTAMP WITHOUT TIME ZONE,
    is_deleted SMALLINT DEFAULT 0
);

ALTER TABLE public.user_work_time
    ADD COLUMN IF NOT EXISTS end_date DATE;

COMMENT ON TABLE public.user_work_time IS '人员工作时间表';
COMMENT ON COLUMN public.user_work_time.id IS '主键';
COMMENT ON COLUMN public.user_work_time.user_id IS '用户ID';
COMMENT ON COLUMN public.user_work_time.work_date IS '工作日期';
COMMENT ON COLUMN public.user_work_time.end_date IS '结束日期，跨天夜班时使用';
COMMENT ON COLUMN public.user_work_time.start_time IS '开始时间';
COMMENT ON COLUMN public.user_work_time.end_time IS '结束时间';
COMMENT ON COLUMN public.user_work_time.shift_type IS '班次类型';
COMMENT ON COLUMN public.user_work_time.status IS '状态（0正常 1停用）';
COMMENT ON COLUMN public.user_work_time.remark IS '备注';
COMMENT ON COLUMN public.user_work_time.created_by IS '创建人';
COMMENT ON COLUMN public.user_work_time.created_at IS '创建时间';
COMMENT ON COLUMN public.user_work_time.updated_by IS '更新人';
COMMENT ON COLUMN public.user_work_time.updated_at IS '更新时间';
COMMENT ON COLUMN public.user_work_time.is_deleted IS '软删除标记';

CREATE INDEX IF NOT EXISTS idx_user_work_time_user_date
    ON public.user_work_time (user_id, work_date, end_date);

CREATE INDEX IF NOT EXISTS idx_user_work_time_status
    ON public.user_work_time (status, is_deleted);
