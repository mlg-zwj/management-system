"""采购会话意图、附件识别和执行结果消息 façade。"""

from __future__ import annotations

from backend.app.modules.procurement.adapters.query_attachments import (
    PROCUREMENT_FILE_EXTENSIONS,
    has_procurement_file,
    is_procurement_attachment,
    resolve_procurement_attachment,
)
from backend.app.modules.procurement.adapters.query_auth import procurement_token
from backend.app.modules.procurement.adapters.query_context import (
    detail_query_missing_explicit_order_no,
    is_procurement_followup_query,
    is_procurement_order_list_request,
    query_context_patch,
    query_detail_content_allowed,
    query_has_order_filter,
    query_question,
    resolve_procurement_followup_query,
    user_supplied_order_code,
)
from backend.app.modules.procurement.adapters.query_followup_action import (
    explicit_procurement_followup_action_route,
    extract_procurement_followup_payload,
)
from backend.app.modules.procurement.adapters.query_intent_keywords import (
    PROCUREMENT_ARRIVAL_CONTENT_KEYWORDS,
    PROCUREMENT_CODE_RE,
    PROCUREMENT_DELIVERY_CONTENT_KEYWORDS,
    PROCUREMENT_DETAIL_CONTENT_KEYWORDS,
    PROCUREMENT_INBOUND_CONTENT_KEYWORDS,
    PROCUREMENT_KEYWORDS,
    PROCUREMENT_ORDER_CODE_RE,
    PROCUREMENT_QUERY_ACTION_KEYWORDS,
    PROCUREMENT_QUERY_OBJECT_KEYWORDS,
    PROCUREMENT_QUERY_STOPWORDS,
    arrival_content_requested,
    delivery_content_requested,
    detail_content_requested,
    extract_procurement_query,
    fallback_has_procurement_query_intent,
    has_procurement_intent,
    has_procurement_query_action,
    inbound_content_requested,
)
from backend.app.modules.procurement.adapters.query_result_messages import (
    compact_procurement_result,
    procurement_failure_message,
    procurement_success_message,
)

__all__ = [
    "PROCUREMENT_ARRIVAL_CONTENT_KEYWORDS",
    "PROCUREMENT_CODE_RE",
    "PROCUREMENT_DELIVERY_CONTENT_KEYWORDS",
    "PROCUREMENT_DETAIL_CONTENT_KEYWORDS",
    "PROCUREMENT_FILE_EXTENSIONS",
    "PROCUREMENT_INBOUND_CONTENT_KEYWORDS",
    "PROCUREMENT_KEYWORDS",
    "PROCUREMENT_ORDER_CODE_RE",
    "PROCUREMENT_QUERY_ACTION_KEYWORDS",
    "PROCUREMENT_QUERY_OBJECT_KEYWORDS",
    "PROCUREMENT_QUERY_STOPWORDS",
    "arrival_content_requested",
    "compact_procurement_result",
    "delivery_content_requested",
    "detail_content_requested",
    "detail_query_missing_explicit_order_no",
    "explicit_procurement_followup_action_route",
    "extract_procurement_followup_payload",
    "extract_procurement_query",
    "fallback_has_procurement_query_intent",
    "has_procurement_file",
    "has_procurement_intent",
    "has_procurement_query_action",
    "inbound_content_requested",
    "is_procurement_attachment",
    "is_procurement_followup_query",
    "is_procurement_order_list_request",
    "procurement_failure_message",
    "procurement_success_message",
    "procurement_token",
    "query_context_patch",
    "query_detail_content_allowed",
    "query_has_order_filter",
    "query_question",
    "resolve_procurement_attachment",
    "resolve_procurement_followup_query",
    "user_supplied_order_code",
]
