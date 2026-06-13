from pathlib import Path


AGENT_ROOT = Path(__file__).resolve().parents[1]
SESSION_CONVERSATION = AGENT_ROOT / "frontend" / "src" / "components" / "SessionConversation.tsx"
FRONTEND_API = AGENT_ROOT / "frontend" / "src" / "lib" / "api.ts"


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
