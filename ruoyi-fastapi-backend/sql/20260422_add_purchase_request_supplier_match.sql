-- 阶段三：采购申请供应商规则匹配

CREATE TABLE IF NOT EXISTS public.purchase_request_supplier_match_rule (
    id BIGSERIAL PRIMARY KEY,
    material_category VARCHAR(50),
    material_id BIGINT,
    supplier_id BIGINT NOT NULL,
    supplier_name VARCHAR(200),
    priority BIGINT DEFAULT 100,
    status VARCHAR(20) DEFAULT 'active',
    remark VARCHAR(500),
    created_by BIGINT,
    created_at TIMESTAMP DEFAULT now(),
    updated_by BIGINT,
    updated_at TIMESTAMP
);

COMMENT ON TABLE public.purchase_request_supplier_match_rule IS '采购申请供应商匹配规则表';
COMMENT ON COLUMN public.purchase_request_supplier_match_rule.material_category IS '物料分类';
COMMENT ON COLUMN public.purchase_request_supplier_match_rule.material_id IS '物料ID，可空表示按分类规则匹配';
COMMENT ON COLUMN public.purchase_request_supplier_match_rule.supplier_id IS '供应商ID';
COMMENT ON COLUMN public.purchase_request_supplier_match_rule.priority IS '优先级，值越小越优先';
COMMENT ON COLUMN public.purchase_request_supplier_match_rule.status IS '状态：active/inactive';

CREATE INDEX IF NOT EXISTS idx_purchase_request_supplier_match_rule_category
    ON public.purchase_request_supplier_match_rule (material_category);

CREATE TABLE IF NOT EXISTS public.purchase_request_supplier_candidate (
    id BIGSERIAL PRIMARY KEY,
    request_id BIGINT,
    request_detail_id BIGINT NOT NULL,
    material_id BIGINT,
    material_category VARCHAR(50),
    partner_id BIGINT NOT NULL,
    partner_name VARCHAR(200),
    match_score NUMERIC(10, 2) DEFAULT 0,
    rank_score NUMERIC(10, 2) DEFAULT 0,
    total_score NUMERIC(10, 2) DEFAULT 0,
    match_reason VARCHAR(500),
    source_type VARCHAR(50),
    rank_no BIGINT,
    is_final SMALLINT DEFAULT 0,
    rule_version VARCHAR(50),
    created_by BIGINT,
    created_at TIMESTAMP DEFAULT now(),
    updated_at TIMESTAMP
);

COMMENT ON TABLE public.purchase_request_supplier_candidate IS '采购申请供应商候选表';
COMMENT ON COLUMN public.purchase_request_supplier_candidate.request_detail_id IS '采购申请明细ID';
COMMENT ON COLUMN public.purchase_request_supplier_candidate.partner_id IS '候选供应商ID';
COMMENT ON COLUMN public.purchase_request_supplier_candidate.match_score IS '匹配分';
COMMENT ON COLUMN public.purchase_request_supplier_candidate.rank_score IS '排序分';
COMMENT ON COLUMN public.purchase_request_supplier_candidate.total_score IS '总分';
COMMENT ON COLUMN public.purchase_request_supplier_candidate.match_reason IS '匹配原因';
COMMENT ON COLUMN public.purchase_request_supplier_candidate.source_type IS '候选来源：existing_detail/material_supplier/match_rule';
COMMENT ON COLUMN public.purchase_request_supplier_candidate.rank_no IS '候选排名';
COMMENT ON COLUMN public.purchase_request_supplier_candidate.is_final IS '是否最终供应商';

CREATE UNIQUE INDEX IF NOT EXISTS ux_purchase_request_supplier_candidate_detail_partner
    ON public.purchase_request_supplier_candidate (request_detail_id, partner_id);

CREATE INDEX IF NOT EXISTS idx_purchase_request_supplier_candidate_detail_id
    ON public.purchase_request_supplier_candidate (request_detail_id);
