from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType


def _load_script() -> ModuleType:
    path = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "dev"
        / "cleanup_procurement_orders.py"
    )
    spec = importlib.util.spec_from_file_location("cleanup_procurement_orders", path)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_order_bound_session_is_soft_deleted_by_default() -> None:
    script = _load_script()

    title, state, changed, action = script.cleanup_procurement_session_state(
        "supplier order",
        {
            "status": "supplier_order_session",
            "sessionKind": "supplier_order_session",
            "supplier_order_id": "order-1",
            "supplier_order": {"id": "order-1"},
        },
        now_iso="2026-06-18T00:00:00+00:00",
        keep_order_sessions=False,
    )

    assert changed is True
    assert action == "soft_delete"
    assert title == "[deleted]"
    assert state == {
        "status": "deleted",
        "deleted_at": "2026-06-18T00:00:00+00:00",
    }


def test_resident_session_clears_procurement_order_snapshots() -> None:
    script = _load_script()

    title, state, changed, action = script.cleanup_procurement_session_state(
        "supplier resident",
        {
            "status": "supplier_resident_active",
            "sessionKind": "supplier_resident",
            "roleResidentKey": "supplier",
            "supplier_orders": [{"id": "assignment-1"}],
            "messages": [
                {"role": "assistant", "content": "welcome"},
                {
                    "role": "assistant",
                    "content": "order",
                    "supplierOrderId": "assignment-1",
                },
            ],
        },
        now_iso="2026-06-18T00:00:00+00:00",
        keep_order_sessions=False,
    )

    assert changed is True
    assert action == "update"
    assert title == "supplier resident"
    assert state["status"] == "supplier_resident_idle"
    assert state["supplier_orders"] == []
    assert state["messages"] == [{"role": "assistant", "content": "welcome"}]


def test_purchase_resident_session_clears_buyer_task_lists() -> None:
    script = _load_script()

    _title, state, changed, action = script.cleanup_procurement_session_state(
        "purchase resident",
        {
            "sessionKind": "purchase_user_resident",
            "roleResidentKey": "purchase_user",
            "buyer_procurement_tasks": [{"id": "task-1"}],
            "buyer_quote_notifications": [{"id": "quote-1"}],
            "supplier_order_sessions": [{"id": "session-1"}],
        },
        now_iso="2026-06-18T00:00:00+00:00",
        keep_order_sessions=False,
    )

    assert changed is True
    assert action == "update"
    assert state["buyer_procurement_tasks"] == []
    assert state["buyer_procurement_task_history"] == []
    assert state["buyer_quote_notifications"] == []
    assert state["buyer_supplier_reply_notifications"] == []
    assert state["supplier_order_sessions"] == []


def test_database_url_defaults_to_root_dev_compose_when_env_is_empty() -> None:
    script = _load_script()

    assert (
        script.resolve_database_url(None, env={})
        == "postgresql+asyncpg://agent:agent@127.0.0.1:15432/agent"
    )
