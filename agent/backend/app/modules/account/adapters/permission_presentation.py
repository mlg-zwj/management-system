"""账户权限确认卡和结果展示适配。"""

from __future__ import annotations

import hashlib
import json
from typing import Any


def pending_change(result: dict[str, Any]) -> dict[str, Any]:
    pending = result.get("pendingChange")
    if not isinstance(pending, dict):
        return {}
    normalized = {**pending}
    if not str(normalized.get("changeId") or "").strip():
        normalized["changeId"] = f"account-permission:{stable_hash(normalized)}"
    return normalized


def interaction(pending_change: dict[str, Any]) -> dict[str, Any]:
    change_id = str(pending_change.get("changeId") or "").strip()
    return {
        "id": f"account-permission-apply:{change_id or stable_hash(pending_change)}",
        "type": "approval",
        "title": "确认账户权限变更",
        "message": f"确认后会写入 ERP。{change_summary(pending_change)}",
        "actionType": "account.permission.apply",
        "riskLevel": "high",
        "values": {"changeId": change_id},
        "submitLabel": "确认写入",
    }


def change_summary(pending_change: dict[str, Any]) -> str:
    operation = str(pending_change.get("operation") or "")
    if operation == "assign_user_roles":
        target_user_id = pending_change.get("targetUserId")
        before_roles = list_any(pending_change.get("beforeRoleIds"))
        after_roles = list_any(pending_change.get("afterRoleIds"))
        return f"用户 {target_user_id} 的角色将从 {before_roles} 调整为 {after_roles}。"
    if operation == "update_role_menus":
        role_id = pending_change.get("roleId")
        before_menus = list_any(pending_change.get("beforeMenuIds"))
        after_menus = list_any(pending_change.get("afterMenuIds"))
        return f"角色 {role_id} 的菜单权限将从 {len(before_menus)} 项调整为 {len(after_menus)} 项。"
    return "请核对本次账户权限变更。"


def message(result: dict[str, Any]) -> str:
    backend_message = str(result.get("message") or "").strip()
    if backend_message:
        return backend_message
    status = str(result.get("status") or "")
    if status == "ok":
        return "账户权限操作已完成。"
    if status == "pending_confirmation":
        return "已生成权限变更预览，请确认后再写入 ERP。"
    return "账户权限操作失败，请检查返回信息。"


def widgets(result: dict[str, Any]) -> list[dict[str, Any]]:
    del result
    return []


def list_any(value: Any) -> list[Any]:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def stable_hash(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]
