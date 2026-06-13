import re
from pathlib import Path


AGENT_ROOT = Path(__file__).resolve().parents[1]
AI_RICH_MESSAGE = AGENT_ROOT / "frontend" / "src" / "components" / "AiRichMessage.tsx"
SESSION_CONVERSATION = AGENT_ROOT / "frontend" / "src" / "components" / "SessionConversation.tsx"
FRONTEND_API = AGENT_ROOT / "frontend" / "src" / "lib" / "api.ts"
BACKEND_SERVICE = AGENT_ROOT / "backend" / "app" / "agent" / "service.py"


def test_scheduling_order_parts_intent_is_deterministic_entry() -> None:
    source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    assert "function schedulingOrderPartsIntent" in source
    assert "extractSchedulingOrderFromText(text)" in source
    assert "零件清单|零件明细|零件列表|零件|件号|part" in source
    assert "function showSchedulingOrderPartsFromChat" in source

    parts_entry = source.index("schedulingOrderPartsIntent(cleanContent)")
    processing_entry = source.index("partProcessingStatusIntent(cleanContent)")
    assert parts_entry < processing_entry


def test_scheduling_order_parts_frontend_uses_read_only_parts_endpoint() -> None:
    source = FRONTEND_API.read_text(encoding="utf-8")

    assert "export async function listEmbeddedSchedulingOrderParts" in source
    assert "/scheduling/api/order-scheduling/parts/?order=" in source
    assert "method: \"GET\"" in source


def test_scheduling_urgent_order_view_is_supported_after_intent_match() -> None:
    source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    assert 'return "urgent_order"' in source
    assert 'view !== "urgent_order"' in source
    assert 'view === "urgent_order"' in source
    assert 'readOnly: "1",' in source

    urgent_query = source.split('view === "gantt"', 1)[1].split('const message =', 1)[0]
    urgent_branch = urgent_query.rsplit(': {', 1)[-1]
    assert 'readOnly: "1"' not in urgent_branch


def test_scheduling_suggested_question_ui_action_prompt_is_preserved() -> None:
    rich_source = AI_RICH_MESSAGE.read_text(encoding="utf-8")
    conversation_source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    assert "prompt?: string | null;" in rich_source

    normalize_block = conversation_source.split("function normalizeUiActions", 1)[1].split(
        "function normalizeMessageWidgets",
        1,
    )[0]
    assert re.search(r"prompt\s*:\s*getString\([^)]*action\.prompt", normalize_block)


def test_scheduling_suggested_question_action_type_exists() -> None:
    rich_source = AI_RICH_MESSAGE.read_text(encoding="utf-8")
    backend_source = BACKEND_SERVICE.read_text(encoding="utf-8")

    assert 'action.actionType === "chat.suggested_question.send"' in rich_source
    assert re.search(r'"actionType"\s*:\s*"chat\.suggested_question\.send"', backend_source)


def test_session_conversation_queues_suggested_question_prompt() -> None:
    source = SESSION_CONVERSATION.read_text(encoding="utf-8")

    assert "onUiActionClick=" in source
    assert "chat.suggested_question.send" in source
    assert re.search(r"queuePreparedMessage\(\s*action\.prompt", source)


def test_scheduling_suggested_questions_render_as_compact_guidance() -> None:
    rich_source = AI_RICH_MESSAGE.read_text(encoding="utf-8")
    style_source = (AGENT_ROOT / "frontend" / "src" / "app" / "globals.css").read_text(encoding="utf-8")

    assert "下一步建议" in rich_source
    assert "ai-suggested-question-chip" in rich_source
    assert ".ai-suggested-question-list" in style_source
    assert "flex-wrap: wrap;" in style_source


def test_scheduling_suggested_question_shortcuts_cover_phase_one_topics() -> None:
    source = BACKEND_SERVICE.read_text(encoding="utf-8")

    for phrase in ["待排产", "工单零件", "工序工时", "预排产", "委外建议", "甘特图", "机台排程"]:
        assert phrase in source


def test_scheduling_list_orders_does_not_suggest_same_query_again() -> None:
    source = BACKEND_SERVICE.read_text(encoding="utf-8")

    list_orders_block = source.split('if intent == "list_orders":', 1)[1].split('elif intent == "order_parts":', 1)[0]

    assert "看看现在有哪些工单待排产" not in list_orders_block
    assert "查看工单零件" in list_orders_block
    assert "查看工序工时" in list_orders_block
