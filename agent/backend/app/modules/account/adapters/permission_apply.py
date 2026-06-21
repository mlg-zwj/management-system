"""账户权限确认写入的纯判断规则。"""

from __future__ import annotations

from typing import Any

MISSING_PENDING_MESSAGE = "没有找到待确认的账户权限变更，请重新生成确认卡片。"
CANCELLED_MESSAGE = "已取消账户权限变更，未写入 ERP。"
CONFIRMATION_REQUIRED_MESSAGE = "账户权限变更需要明确点击确认后才能写入 ERP。"


def change_id(payload: dict[str, Any]) -> str:
    return str(payload.get("changeId") or payload.get("change_id") or "").strip()


def pending_matches(change_id: str, pending_change: dict[str, Any]) -> bool:
    return bool(change_id) and str(pending_change.get("changeId") or "") == change_id


def is_cancelled(payload: dict[str, Any]) -> bool:
    return payload.get("accepted") is False or str(payload.get("action") or "").strip().lower() == "cancel"


def is_accepted(payload: dict[str, Any]) -> bool:
    return payload.get("accepted") is True
