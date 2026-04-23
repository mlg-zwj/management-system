ALTER TABLE public.purchase_request_supplier_match_rule
    ADD COLUMN IF NOT EXISTS keyword_text TEXT;

ALTER TABLE public.purchase_request_supplier_match_rule
    ADD COLUMN IF NOT EXISTS is_exact SMALLINT DEFAULT 0;

ALTER TABLE public.purchase_request_supplier_match_rule
    ADD COLUMN IF NOT EXISTS start_date DATE;

ALTER TABLE public.purchase_request_supplier_match_rule
    ADD COLUMN IF NOT EXISTS end_date DATE;

ALTER TABLE public.purchase_request_supplier_match_rule
    ADD COLUMN IF NOT EXISTS force_split SMALLINT DEFAULT 0;

ALTER TABLE public.purchase_request_supplier_match_rule
    ADD COLUMN IF NOT EXISTS legacy_category_name VARCHAR(200);

ALTER TABLE public.purchase_request_supplier_match_rule
    ADD COLUMN IF NOT EXISTS source_system VARCHAR(50);

ALTER TABLE public.purchase_request_supplier_match_rule
    ADD COLUMN IF NOT EXISTS source_rule_id BIGINT;

COMMENT ON COLUMN public.purchase_request_supplier_match_rule.keyword_text IS '关键词规则文本，多个关键词用逗号分隔';
COMMENT ON COLUMN public.purchase_request_supplier_match_rule.is_exact IS '是否精确匹配：0-否 1-是';
COMMENT ON COLUMN public.purchase_request_supplier_match_rule.start_date IS '规则生效开始日期';
COMMENT ON COLUMN public.purchase_request_supplier_match_rule.end_date IS '规则生效结束日期';
COMMENT ON COLUMN public.purchase_request_supplier_match_rule.force_split IS '是否建议独立拆分：0-否 1-是';
COMMENT ON COLUMN public.purchase_request_supplier_match_rule.legacy_category_name IS '旧系统分类名称';
COMMENT ON COLUMN public.purchase_request_supplier_match_rule.source_system IS '规则来源系统';
COMMENT ON COLUMN public.purchase_request_supplier_match_rule.source_rule_id IS '来源系统规则ID';

CREATE UNIQUE INDEX IF NOT EXISTS ux_purchase_request_supplier_match_rule_source
    ON public.purchase_request_supplier_match_rule (source_system, source_rule_id)
    WHERE source_system IS NOT NULL AND source_rule_id IS NOT NULL;
