from __future__ import annotations

from backend.app.modules.account.adapters import permission_presentation


def test_pending_change_adds_stable_change_id() -> None:
    result = {
        "pendingChange": {
            "operation": "assign_user_roles",
            "targetUserId": 12,
            "beforeRoleIds": [2],
            "afterRoleIds": [2, 5],
        }
    }

    pending = permission_presentation.pending_change(result)

    assert pending["changeId"].startswith("account-permission:")
    assert permission_presentation.pending_change(result)["changeId"] == pending["changeId"]


def test_permission_interaction_summarizes_user_role_change() -> None:
    pending = {
        "changeId": "abc123",
        "operation": "assign_user_roles",
        "targetUserId": 12,
        "beforeRoleIds": [2],
        "afterRoleIds": [2, 5],
    }

    interaction = permission_presentation.interaction(pending)

    assert interaction["id"] == "account-permission-apply:abc123"
    assert interaction["actionType"] == "account.permission.apply"
    assert interaction["riskLevel"] == "high"
    assert interaction["values"] == {"changeId": "abc123"}
    assert "用户 12 的角色将从 [2] 调整为 [2, 5]。" in interaction["message"]


def test_permission_change_summary_counts_role_menu_changes() -> None:
    summary = permission_presentation.change_summary(
        {
            "operation": "update_role_menus",
            "roleId": 3,
            "beforeMenuIds": [1, 2],
            "afterMenuIds": [1, 2, 8],
        }
    )

    assert summary == "角色 3 的菜单权限将从 2 项调整为 3 项。"


def test_permission_message_prefers_backend_message_and_falls_back_by_status() -> None:
    assert permission_presentation.message({"status": "ok", "message": "done"}) == "done"
    assert permission_presentation.message({"status": "ok"}) == "账户权限操作已完成。"
    assert permission_presentation.message({"status": "pending_confirmation"}) == "已生成权限变更预览，请确认后再写入 ERP。"
    assert permission_presentation.message({"status": "erp_error"}) == "账户权限操作失败，请检查返回信息。"
    assert permission_presentation.widgets({"status": "ok"}) == []
