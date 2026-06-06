CREATE TABLE IF NOT EXISTS public.purchase_supplier_ai_dispatch (
    id BIGSERIAL PRIMARY KEY,
    source_type VARCHAR(50) NOT NULL,
    source_id BIGINT NOT NULL,
    source_no VARCHAR(100),
    supplier_id BIGINT NOT NULL,
    supplier_code VARCHAR(100),
    supplier_name VARCHAR(200),
    stage VARCHAR(30) NOT NULL DEFAULT 'quote',
    status VARCHAR(50) NOT NULL DEFAULT 'quote_pending',
    priority_index INTEGER DEFAULT 0,
    payload JSONB DEFAULT '{}'::jsonb,
    reply JSONB,
    published_at TIMESTAMP,
    replied_at TIMESTAMP,
    deadline_at TIMESTAMP,
    expired_at TIMESTAMP,
    submitted_to_erp_at TIMESTAMP,
    closed_at TIMESTAMP,
    closed_reason VARCHAR(500),
    external_order_id VARCHAR(100),
    external_session_id VARCHAR(100),
    remark VARCHAR(500),
    created_by BIGINT,
    updated_by BIGINT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_deleted SMALLINT DEFAULT 0
);

COMMENT ON TABLE public.purchase_supplier_ai_dispatch IS '采购供应商 AI 派发任务表';
COMMENT ON COLUMN public.purchase_supplier_ai_dispatch.source_type IS '来源类型：purchase_order/split_group/purchase_request';
COMMENT ON COLUMN public.purchase_supplier_ai_dispatch.source_id IS 'ERP 来源单据 ID';
COMMENT ON COLUMN public.purchase_supplier_ai_dispatch.source_no IS 'ERP 来源单据编号';
COMMENT ON COLUMN public.purchase_supplier_ai_dispatch.supplier_id IS '供应商 partner.id';
COMMENT ON COLUMN public.purchase_supplier_ai_dispatch.stage IS '阶段：quote/accept/followup';
COMMENT ON COLUMN public.purchase_supplier_ai_dispatch.status IS '当前状态';
COMMENT ON COLUMN public.purchase_supplier_ai_dispatch.payload IS '派发给供应商的订单内容快照';
COMMENT ON COLUMN public.purchase_supplier_ai_dispatch.reply IS '供应商最新回复或报价内容';
COMMENT ON COLUMN public.purchase_supplier_ai_dispatch.external_session_id IS '外部采购 AI 会话 ID';

CREATE INDEX IF NOT EXISTS idx_ps_ai_dispatch_source
    ON public.purchase_supplier_ai_dispatch (source_type, source_id);

CREATE INDEX IF NOT EXISTS idx_ps_ai_dispatch_supplier_status
    ON public.purchase_supplier_ai_dispatch (supplier_id, stage, status);

CREATE INDEX IF NOT EXISTS idx_ps_ai_dispatch_external_session
    ON public.purchase_supplier_ai_dispatch (external_session_id);

CREATE INDEX IF NOT EXISTS idx_ps_ai_dispatch_deadline
    ON public.purchase_supplier_ai_dispatch (deadline_at);

CREATE TABLE IF NOT EXISTS public.purchase_supplier_ai_message (
    id BIGSERIAL PRIMARY KEY,
    dispatch_id BIGINT NOT NULL,
    external_session_id VARCHAR(100),
    external_message_id VARCHAR(100),
    event_type VARCHAR(50),
    role VARCHAR(30) NOT NULL,
    content TEXT,
    payload JSONB,
    sender_user_id BIGINT,
    sender_name VARCHAR(100),
    sequence_no INTEGER DEFAULT 0,
    occurred_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE public.purchase_supplier_ai_message IS '采购供应商 AI 派发消息表';
COMMENT ON COLUMN public.purchase_supplier_ai_message.dispatch_id IS 'purchase_supplier_ai_dispatch.id';
COMMENT ON COLUMN public.purchase_supplier_ai_message.external_session_id IS '外部采购 AI 会话 ID';
COMMENT ON COLUMN public.purchase_supplier_ai_message.external_message_id IS '外部消息 ID';
COMMENT ON COLUMN public.purchase_supplier_ai_message.event_type IS '事件类型：message/status_change/callback/snapshot';
COMMENT ON COLUMN public.purchase_supplier_ai_message.role IS '角色：supplier/procurement/ai/system';
COMMENT ON COLUMN public.purchase_supplier_ai_message.payload IS '消息或事件原始载荷';

CREATE INDEX IF NOT EXISTS idx_ps_ai_message_dispatch_time
    ON public.purchase_supplier_ai_message (dispatch_id, created_at);

CREATE INDEX IF NOT EXISTS idx_ps_ai_message_external_session
    ON public.purchase_supplier_ai_message (external_session_id);

CREATE INDEX IF NOT EXISTS idx_ps_ai_message_external_message
    ON public.purchase_supplier_ai_message (external_message_id);
