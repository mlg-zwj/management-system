ALTER TABLE public.purchase_request_detail
    ADD COLUMN IF NOT EXISTS supplier_source VARCHAR(50);

COMMENT ON COLUMN public.purchase_request_detail.supplier_source IS '供应商来源：default_material/rule_match/ranking_first/manual_assign';

ALTER TABLE public.purchase_request_detail
    ADD COLUMN IF NOT EXISTS supplier_confirmed_flag SMALLINT DEFAULT 0;

COMMENT ON COLUMN public.purchase_request_detail.supplier_confirmed_flag IS '是否已确认最终供应商：0-否 1-是';

ALTER TABLE public.purchase_request_detail
    ADD COLUMN IF NOT EXISTS need_supplier_ranking SMALLINT DEFAULT 1;

COMMENT ON COLUMN public.purchase_request_detail.need_supplier_ranking IS '是否需要供应商排序：0-否 1-是';

ALTER TABLE public.purchase_request_detail
    ADD COLUMN IF NOT EXISTS selection_rule_version VARCHAR(50);

COMMENT ON COLUMN public.purchase_request_detail.selection_rule_version IS '供应商选择规则版本';

ALTER TABLE public.purchase_request_detail
    ADD COLUMN IF NOT EXISTS final_price_source VARCHAR(50);

COMMENT ON COLUMN public.purchase_request_detail.final_price_source IS '最终价格来源';

ALTER TABLE public.purchase_request_supplier_candidate
    ADD COLUMN IF NOT EXISTS price_score NUMERIC(10, 2) DEFAULT 0;

ALTER TABLE public.purchase_request_supplier_candidate
    ADD COLUMN IF NOT EXISTS delivery_score NUMERIC(10, 2) DEFAULT 0;

ALTER TABLE public.purchase_request_supplier_candidate
    ADD COLUMN IF NOT EXISTS quality_score NUMERIC(10, 2) DEFAULT 0;

ALTER TABLE public.purchase_request_supplier_candidate
    ADD COLUMN IF NOT EXISTS cooperation_score NUMERIC(10, 2) DEFAULT 0;

ALTER TABLE public.purchase_request_supplier_candidate
    ADD COLUMN IF NOT EXISTS manual_adjust_score NUMERIC(10, 2) DEFAULT 0;

ALTER TABLE public.purchase_request_supplier_candidate
    ADD COLUMN IF NOT EXISTS updated_by BIGINT;

COMMENT ON COLUMN public.purchase_request_supplier_candidate.price_score IS '价格评分';
COMMENT ON COLUMN public.purchase_request_supplier_candidate.delivery_score IS '交期评分';
COMMENT ON COLUMN public.purchase_request_supplier_candidate.quality_score IS '质量评分';
COMMENT ON COLUMN public.purchase_request_supplier_candidate.cooperation_score IS '合作评分';
COMMENT ON COLUMN public.purchase_request_supplier_candidate.manual_adjust_score IS '人工调分';
COMMENT ON COLUMN public.purchase_request_supplier_candidate.updated_by IS '更新人';

CREATE TABLE IF NOT EXISTS public.purchase_request_supplier_decision (
    id BIGSERIAL PRIMARY KEY,
    request_id BIGINT,
    request_detail_id BIGINT NOT NULL,
    candidate_id BIGINT,
    partner_id BIGINT NOT NULL,
    partner_name VARCHAR(200),
    decision_type VARCHAR(50),
    supplier_source VARCHAR(50),
    source_type VARCHAR(100),
    rank_no BIGINT,
    match_score NUMERIC(10, 2) DEFAULT 0,
    rank_score NUMERIC(10, 2) DEFAULT 0,
    total_score NUMERIC(10, 2) DEFAULT 0,
    decision_remark TEXT,
    confirmed_by BIGINT,
    confirmed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT now()
);

COMMENT ON TABLE public.purchase_request_supplier_decision IS '采购申请供应商确认记录表';
COMMENT ON COLUMN public.purchase_request_supplier_decision.request_id IS '采购申请ID';
COMMENT ON COLUMN public.purchase_request_supplier_decision.request_detail_id IS '采购申请明细ID';
COMMENT ON COLUMN public.purchase_request_supplier_decision.candidate_id IS '候选供应商记录ID';
COMMENT ON COLUMN public.purchase_request_supplier_decision.partner_id IS '最终确认供应商ID';
COMMENT ON COLUMN public.purchase_request_supplier_decision.partner_name IS '最终确认供应商名称';
COMMENT ON COLUMN public.purchase_request_supplier_decision.decision_type IS '决策类型：confirm_top/manual_override';
COMMENT ON COLUMN public.purchase_request_supplier_decision.supplier_source IS '供应商来源';
COMMENT ON COLUMN public.purchase_request_supplier_decision.source_type IS '候选来源快照';
COMMENT ON COLUMN public.purchase_request_supplier_decision.rank_no IS '确认时排名';
COMMENT ON COLUMN public.purchase_request_supplier_decision.match_score IS '匹配分';
COMMENT ON COLUMN public.purchase_request_supplier_decision.rank_score IS '排序分';
COMMENT ON COLUMN public.purchase_request_supplier_decision.total_score IS '总分';
COMMENT ON COLUMN public.purchase_request_supplier_decision.decision_remark IS '确认说明';
COMMENT ON COLUMN public.purchase_request_supplier_decision.confirmed_by IS '确认人';
COMMENT ON COLUMN public.purchase_request_supplier_decision.confirmed_at IS '确认时间';

CREATE INDEX IF NOT EXISTS idx_purchase_request_supplier_decision_detail_id
    ON public.purchase_request_supplier_decision (request_detail_id, id DESC);
