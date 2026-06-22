"""ERP account permission diagnostics and guarded permission-change preview."""

from __future__ import annotations

from typing import Any

import httpx

from backend.app.agent.skills.erp_context import normalize_erp_context
from backend.app.workflow.procurement.client import ProcurementApiClient, ProcurementApiError

USER_ROLE_EDIT_PERMISSION = "system:user:edit"
ROLE_MENU_EDIT_PERMISSION = "system:role:edit"


def run_account_permission_query_skill(
    *,
    base_url: str | None,
    token: str | None,
    question: str,
    intent: str | None = None,
    target_user_id: int | str | None = None,
    role_ids: list[int] | tuple[int, ...] | str | None = None,
    role_id: int | str | None = None,
    menu_ids: list[int] | tuple[int, ...] | str | None = None,
    timeout: float = 30.0,
) -> dict[str, Any]:
    """Diagnose ERP permissions or prepare a confirmed write request."""

    request = {
        "intent": _normalize_intent(intent),
        "question": question.strip(),
        "targetUserId": _to_int(target_user_id),
        "roleIds": _int_list(role_ids),
        "roleId": _to_int(role_id),
        "menuIds": _int_list(menu_ids),
        "readOnly": True,
    }
    if not (base_url or "").strip():
        return _error_result(request, "missing_config", "尚未配置 ERP 地址，不能读取账户权限。")
    if not (token or "").strip():
        return _error_result(request, "missing_token", "缺少 ERP 登录 token，不能读取账户权限。")

    try:
        client = ProcurementApiClient(base_url.strip(), token=token, timeout=timeout)
        raw_context = client.current_user_context()
        context = normalize_erp_context(raw_context)
        request["operator"] = {
            "userId": context.get("userId"),
            "userName": context.get("userName"),
        }
        if request["intent"] == "assign_user_roles":
            return _prepare_user_role_change(client, request, context)
        if request["intent"] == "update_role_menus":
            return _prepare_role_menu_change(client, request, context)
        return _diagnose_result(request, context, raw_context)
    except ProcurementApiError as exc:
        status = "erp_auth_error" if exc.status_code in {401, 403} else "erp_error"
        return _error_result(
            request,
            status,
            exc.message,
            errors=[
                {
                    "step": "erp.account_permission.query",
                    "method": exc.method,
                    "path": exc.path,
                    "statusCode": exc.status_code,
                    "error": exc.message,
                }
            ],
        )
    except (ValueError, httpx.HTTPError) as exc:
        return _error_result(
            request,
            "connection_error",
            f"连接 ERP 账户权限接口失败：{exc}",
            errors=[{"step": "erp.account_permission.query", "error": str(exc)}],
        )


def apply_account_permission_change(
    *,
    base_url: str | None,
    token: str | None,
    pending_change: dict[str, Any],
    timeout: float = 30.0,
) -> dict[str, Any]:
    """Apply one previously previewed permission change after user confirmation."""

    if not (base_url or "").strip():
        return _error_result(pending_change, "missing_config", "尚未配置 ERP 地址，不能修改账户权限。")
    if not (token or "").strip():
        return _error_result(pending_change, "missing_token", "缺少 ERP 登录 token，不能修改账户权限。")
    try:
        client = ProcurementApiClient(base_url.strip(), token=token, timeout=timeout)
        raw_context = client.current_user_context()
        context = normalize_erp_context(raw_context)
        operation = str(pending_change.get("operation") or "")
        if operation == "assign_user_roles":
            return _apply_user_role_change(client, pending_change, context)
        if operation == "update_role_menus":
            return _apply_role_menu_change(client, pending_change, context)
        return _error_result(pending_change, "invalid_request", "待确认权限变更类型无效。")
    except ProcurementApiError as exc:
        status = "erp_auth_error" if exc.status_code in {401, 403} else "erp_error"
        return _error_result(
            pending_change,
            status,
            exc.message,
            errors=[
                {
                    "step": "erp.account_permission.apply",
                    "method": exc.method,
                    "path": exc.path,
                    "statusCode": exc.status_code,
                    "error": exc.message,
                }
            ],
        )
    except (ValueError, httpx.HTTPError) as exc:
        return _error_result(
            pending_change,
            "connection_error",
            f"连接 ERP 账户权限接口失败：{exc}",
            errors=[{"step": "erp.account_permission.apply", "error": str(exc)}],
        )


def _prepare_user_role_change(
    client: ProcurementApiClient,
    request: dict[str, Any],
    context: dict[str, Any],
) -> dict[str, Any]:
    target_user_id = request.get("targetUserId")
    desired_role_ids = _int_list(request.get("roleIds"))
    if not target_user_id or not desired_role_ids:
        return _diagnose_result(
            request,
            context,
            {},
            message="请提供目标 ERP 用户 ID 和确认后要保留的完整角色 ID 列表。",
        )
    if not _has_permission(context, USER_ROLE_EDIT_PERMISSION):
        return _diagnose_result(
            request,
            context,
            {},
            status="permission_denied",
            message="当前 ERP 账号没有 system:user:edit，不能分配用户角色。",
        )
    auth_roles = client.get_user_auth_roles(int(target_user_id))
    assigned_role_ids = _assigned_role_ids(auth_roles.get("roles"))
    pending = {
        "operation": "assign_user_roles",
        "targetUserId": int(target_user_id),
        "beforeRoleIds": assigned_role_ids,
        "afterRoleIds": desired_role_ids,
        "requiredPermission": USER_ROLE_EDIT_PERMISSION,
        "operator": request.get("operator") or {},
    }
    return _preview_result(request, context, pending, auth_roles)


def _prepare_role_menu_change(
    client: ProcurementApiClient,
    request: dict[str, Any],
    context: dict[str, Any],
) -> dict[str, Any]:
    role_id = request.get("roleId")
    desired_menu_ids = _int_list(request.get("menuIds"))
    if not role_id or not desired_menu_ids:
        return _diagnose_result(
            request,
            context,
            {},
            message="请提供目标 ERP 角色 ID 和确认后要保留的完整菜单 ID 列表。",
        )
    if int(role_id) == 1:
        return _diagnose_result(
            request,
            context,
            {},
            status="permission_denied",
            message="超级管理员角色不允许通过账户权限 skill 修改菜单权限。",
        )
    if not _has_permission(context, ROLE_MENU_EDIT_PERMISSION):
        return _diagnose_result(
            request,
            context,
            {},
            status="permission_denied",
            message="当前 ERP 账号没有 system:role:edit，不能修改角色菜单权限。",
        )
    role_detail = client.get_system_role(int(role_id))
    menu_tree = client.get_role_menu_treeselect(int(role_id))
    checked_menu_ids = _int_list(menu_tree.get("checkedKeys") or menu_tree.get("checked_keys"))
    pending = {
        "operation": "update_role_menus",
        "roleId": int(role_id),
        "beforeMenuIds": checked_menu_ids,
        "afterMenuIds": desired_menu_ids,
        "requiredPermission": ROLE_MENU_EDIT_PERMISSION,
        "operator": request.get("operator") or {},
        "roleSnapshot": _role_update_payload(role_detail, desired_menu_ids),
    }
    return _preview_result(request, context, pending, {"role": role_detail, "menuTree": menu_tree})


def _apply_user_role_change(
    client: ProcurementApiClient,
    pending_change: dict[str, Any],
    context: dict[str, Any],
) -> dict[str, Any]:
    if not _has_permission(context, USER_ROLE_EDIT_PERMISSION):
        return _error_result(pending_change, "permission_denied", "当前 ERP 账号没有 system:user:edit。")
    target_user_id = _to_int(pending_change.get("targetUserId"))
    desired_role_ids = _int_list(pending_change.get("afterRoleIds"))
    before_role_ids = _int_list(pending_change.get("beforeRoleIds"))
    current = client.get_user_auth_roles(int(target_user_id))
    current_role_ids = _assigned_role_ids(current.get("roles"))
    if current_role_ids != before_role_ids:
        return _error_result(pending_change, "state_changed", "ERP 用户角色已变化，请重新生成确认卡片。")
    response = client.update_user_auth_roles(int(target_user_id), desired_role_ids)
    verified = client.get_user_auth_roles(int(target_user_id))
    return {
        "status": "ok",
        "intent": "assign_user_roles",
        "operation": "assign_user_roles",
        "message": "ERP 用户角色已更新。",
        "beforeRoleIds": before_role_ids,
        "afterRoleIds": _assigned_role_ids(verified.get("roles")) or desired_role_ids,
        "erpResponse": response,
        "errors": [],
    }


def _apply_role_menu_change(
    client: ProcurementApiClient,
    pending_change: dict[str, Any],
    context: dict[str, Any],
) -> dict[str, Any]:
    if not _has_permission(context, ROLE_MENU_EDIT_PERMISSION):
        return _error_result(pending_change, "permission_denied", "当前 ERP 账号没有 system:role:edit。")
    role_id = _to_int(pending_change.get("roleId"))
    if role_id == 1:
        return _error_result(pending_change, "permission_denied", "不能修改超级管理员角色。")
    desired_menu_ids = _int_list(pending_change.get("afterMenuIds"))
    before_menu_ids = _int_list(pending_change.get("beforeMenuIds"))
    current_tree = client.get_role_menu_treeselect(int(role_id))
    current_menu_ids = _int_list(current_tree.get("checkedKeys") or current_tree.get("checked_keys"))
    if current_menu_ids != before_menu_ids:
        return _error_result(pending_change, "state_changed", "ERP 角色菜单权限已变化，请重新生成确认卡片。")
    role_detail = client.get_system_role(int(role_id))
    payload = _role_update_payload(role_detail, desired_menu_ids)
    response = client.update_system_role(payload)
    verified = client.get_role_menu_treeselect(int(role_id))
    return {
        "status": "ok",
        "intent": "update_role_menus",
        "operation": "update_role_menus",
        "message": "ERP 角色菜单权限已更新。",
        "beforeMenuIds": before_menu_ids,
        "afterMenuIds": _int_list(verified.get("checkedKeys") or verified.get("checked_keys")) or desired_menu_ids,
        "erpResponse": response,
        "errors": [],
    }


def _diagnose_result(
    request: dict[str, Any],
    context: dict[str, Any],
    raw: dict[str, Any],
    *,
    status: str = "ok",
    message: str | None = None,
) -> dict[str, Any]:
    permissions = set(_str_list(context.get("permissions")))
    role_keys = set(_str_list(context.get("roleKeys")))
    diagnostics = {
        "canAssignUserRoles": _has_permission(context, USER_ROLE_EDIT_PERMISSION),
        "canUpdateRoleMenus": _has_permission(context, ROLE_MENU_EDIT_PERMISSION),
        "hasWarehouseQuery": _has_any_permission(
            context,
            {"ai:warehouse:query", "warehouse:partInventory:list", "warehouse:partInventory:query"},
        ),
        "hasPartStatusQuery": _has_any_permission(context, {"partStatus:query"}),
        "roleKeys": sorted(role_keys),
        "permissions": sorted(permissions),
    }
    return {
        "status": status,
        "intent": request.get("intent") or "diagnose",
        "request": request,
        "context": context,
        "raw": raw,
        "diagnostics": diagnostics,
        "message": message or "已读取当前 ERP 账号权限诊断信息。",
        "errors": [],
    }


def _preview_result(
    request: dict[str, Any],
    context: dict[str, Any],
    pending_change: dict[str, Any],
    raw: dict[str, Any],
) -> dict[str, Any]:
    return {
        "status": "pending_confirmation",
        "intent": request.get("intent"),
        "request": request,
        "context": context,
        "pendingChange": pending_change,
        "raw": raw,
        "message": "已生成权限变更预览，请确认后再写入 ERP。",
        "errors": [],
    }


def _error_result(
    request: dict[str, Any],
    status: str,
    message: str,
    *,
    errors: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "status": status,
        "intent": request.get("intent") or request.get("operation") or "diagnose",
        "request": request,
        "message": message,
        "errors": errors or [],
    }


def _role_update_payload(role_detail: dict[str, Any], menu_ids: list[int]) -> dict[str, Any]:
    payload: dict[str, Any] = {}
    for key in (
        "roleId",
        "roleName",
        "roleKey",
        "roleSort",
        "dataScope",
        "menuCheckStrictly",
        "deptCheckStrictly",
        "status",
        "remark",
    ):
        snake_key = _camel_to_snake(key)
        if key in role_detail:
            payload[key] = role_detail[key]
        elif snake_key in role_detail:
            payload[key] = role_detail[snake_key]
    payload["menuIds"] = menu_ids
    return payload


def _assigned_role_ids(roles: Any) -> list[int]:
    result: list[int] = []
    for item in roles if isinstance(roles, list) else []:
        if not isinstance(item, dict):
            continue
        if item.get("flag") is True or item.get("flag") == 1:
            role_id = _to_int(item.get("roleId") or item.get("role_id"))
            if role_id is not None:
                result.append(role_id)
    return sorted(set(result))


def _normalize_intent(value: str | None) -> str:
    intent = str(value or "").strip()
    if intent in {"assign_user_roles", "update_role_menus"}:
        return intent
    return "diagnose"


def _has_permission(context: dict[str, Any], permission: str) -> bool:
    permissions = set(_str_list(context.get("permissions")))
    role_keys = set(_str_list(context.get("roleKeys")))
    return (
        context.get("scopeType") == "admin"
        or "admin" in role_keys
        or "*:*:*" in permissions
        or permission in permissions
    )


def _has_any_permission(context: dict[str, Any], expected: set[str]) -> bool:
    permissions = set(_str_list(context.get("permissions")))
    role_keys = set(_str_list(context.get("roleKeys")))
    return context.get("scopeType") == "admin" or "admin" in role_keys or "*:*:*" in permissions or bool(permissions & expected)


def _int_list(value: Any) -> list[int]:
    if value in (None, ""):
        return []
    items = value
    if isinstance(value, str):
        items = [part.strip() for part in value.split(",")]
    if not isinstance(items, (list, tuple, set)):
        items = [items]
    result: list[int] = []
    for item in items:
        parsed = _to_int(item)
        if parsed is not None:
            result.append(parsed)
    return sorted(set(result))


def _str_list(value: Any) -> list[str]:
    return [str(item) for item in value if item not in (None, "")] if isinstance(value, list) else []


def _to_int(value: Any) -> int | None:
    try:
        if value in (None, ""):
            return None
        return int(value)
    except (TypeError, ValueError):
        return None


def _camel_to_snake(value: str) -> str:
    chars: list[str] = []
    for index, char in enumerate(value):
        if char.isupper() and index:
            chars.append("_")
        chars.append(char.lower())
    return "".join(chars)
