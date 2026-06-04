CREATE TABLE IF NOT EXISTS public.purchase_supplier_ai_conversation_index (
    id bigserial PRIMARY KEY,
    external_session_id varchar(100) NOT NULL,
    external_order_id varchar(100),
    external_inquiry_id varchar(100),
    request_key varchar(200),
    external_provider varchar(50) DEFAULT 'aiduihua',
    biz_stage varchar(30),
    group_id bigint,
    group_no varchar(100),
    order_id bigint,
    order_no varchar(100),
    supplier_id bigint,
    supplier_code varchar(100),
    supplier_name varchar(200),
    status varchar(50),
    last_message_preview text,
    last_message_at timestamp(6) without time zone,
    unread_count_buyer integer NOT NULL DEFAULT 0,
    unread_count_supplier integer NOT NULL DEFAULT 0,
    supplier_visible integer NOT NULL DEFAULT 1,
    created_at timestamp(6) without time zone DEFAULT now(),
    updated_at timestamp(6) without time zone DEFAULT now(),
    is_deleted integer NOT NULL DEFAULT 0
);

COMMENT ON TABLE public.purchase_supplier_ai_conversation_index IS '采购供应商 AI 会话索引表';
COMMENT ON COLUMN public.purchase_supplier_ai_conversation_index.external_session_id IS '外部 AI 会话 ID';
COMMENT ON COLUMN public.purchase_supplier_ai_conversation_index.external_order_id IS '外部 AI 订单 ID';
COMMENT ON COLUMN public.purchase_supplier_ai_conversation_index.group_id IS '采购决策分组 ID';
COMMENT ON COLUMN public.purchase_supplier_ai_conversation_index.order_id IS '采购订单 ID';
COMMENT ON COLUMN public.purchase_supplier_ai_conversation_index.supplier_id IS '供应商 ID';
COMMENT ON COLUMN public.purchase_supplier_ai_conversation_index.unread_count_supplier IS '供应商未读数';
COMMENT ON COLUMN public.purchase_supplier_ai_conversation_index.unread_count_buyer IS '采购方未读数';

CREATE UNIQUE INDEX IF NOT EXISTS uk_purchase_supplier_ai_conv_session
    ON public.purchase_supplier_ai_conversation_index (external_session_id);

CREATE INDEX IF NOT EXISTS idx_purchase_supplier_ai_conv_supplier
    ON public.purchase_supplier_ai_conversation_index (supplier_id, supplier_visible, is_deleted);

CREATE INDEX IF NOT EXISTS idx_purchase_supplier_ai_conv_external_order
    ON public.purchase_supplier_ai_conversation_index (supplier_id, external_order_id);

CREATE INDEX IF NOT EXISTS idx_purchase_supplier_ai_conv_group
    ON public.purchase_supplier_ai_conversation_index (group_id);

CREATE INDEX IF NOT EXISTS idx_purchase_supplier_ai_conv_order
    ON public.purchase_supplier_ai_conversation_index (order_id);
