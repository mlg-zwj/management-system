-- 报价历史：同一邀请重复报价时归档旧版本；按项目+供应商汇总展示
BEGIN;

CREATE TABLE IF NOT EXISTS public.entrust_quotation_history (
    id SERIAL PRIMARY KEY,
    invitation_id INTEGER NOT NULL,
    project_id INTEGER,
    supplier_id INTEGER,
    source_quotation_id INTEGER,
    unit_price NUMERIC(14, 2),
    lead_time_days INTEGER,
    note TEXT,
    lines_json JSONB,
    submitted_by BIGINT,
    submitted_at TIMESTAMP,
    archived_at TIMESTAMP NOT NULL DEFAULT now(),
    created_at TIMESTAMP DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_entrust_quotation_history_invitation
    ON public.entrust_quotation_history (invitation_id, archived_at DESC);

CREATE INDEX IF NOT EXISTS idx_entrust_quotation_history_project_supplier
    ON public.entrust_quotation_history (project_id, supplier_id, archived_at DESC);

COMMENT ON TABLE public.entrust_quotation_history IS '委外报价历史（重复报价时归档）';

COMMIT;
