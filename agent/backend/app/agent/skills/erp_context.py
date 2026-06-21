"""ERP current-user context reader for procurement Agent routing."""

from __future__ import annotations

from typing import Any

import httpx

from backend.app.workflow.procurement.client import ProcurementApiClient, ProcurementApiError


def run_erp_context_skill(
    *,
    base_url: str | None,
    token: str | None,
    timeout: float = 30.0,
) -> dict[str, Any]:
    """Read ERP current user context using the ERP login token."""

    if not (base_url or "").strip():
        return _context_error("missing_config", "尚未配置 ERP 地址，不能读取 ERP 当前用户上下文。")
    if not (token or "").strip():
        return _context_error("missing_token", "缺少 ERP 登录 token，不能确认当前用户角色和权限范围。")

    try:
        client = ProcurementApiClient(base_url.strip(), token=token, timeout=timeout)
        response = client.current_user_context()
    except ProcurementApiError as exc:
        message = exc.message
        status = "erp_error"
        if exc.status_code == 404:
            status = "erp_endpoint_missing"
            message = "ERP 当前用户接口 /getInfo 尚未开放或路径不匹配。"
        elif exc.status_code in {401, 403}:
            status = "erp_auth_error"
            message = "ERP 登录 token 已失效或当前用户无权读取身份上下文。"
        return _context_error(
            status,
            message,
            errors=[
                {
                    "step": "erp.current_user_context",
                    "method": exc.method,
                    "path": exc.path,
                    "statusCode": exc.status_code,
                    "error": exc.message,
                }
            ],
        )
    except (ValueError, httpx.HTTPError) as exc:
        return _context_error(
            "connection_error",
            f"连接 ERP 当前用户接口失败：{exc}",
            errors=[{"step": "erp.current_user_context", "error": str(exc)}],
        )

    return {
        "status": "ok",
        "context": normalize_erp_context(response),
        "raw": response,
        "errors": [],
    }


def normalize_erp_context(payload: dict[str, Any]) -> dict[str, Any]:
    """Normalize Ruoyi /getInfo response into a compact Agent context."""

    source = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    if isinstance(source.get("modelContent"), dict):
        source = source["modelContent"]
    user = _dict(source.get("user"))
    dept = _dict(user.get("dept"))
    roles = _list(source.get("roles"))
    permissions = _list(source.get("permissions"))
    role_objects = _list(user.get("role"))
    role_keys = _role_keys(roles, role_objects)
    partner_id = _first_non_empty(user, "partnerId", "partner_id")
    scope_type = "admin" if _is_admin(user, role_keys) else "supplier" if partner_id else "buyer"
    return {
        "scopeType": scope_type,
        "userId": _first_non_empty(user, "userId", "user_id"),
        "userName": _first_non_empty(user, "userName", "user_name"),
        "nickName": _first_non_empty(user, "nickName", "nick_name"),
        "roleKeys": sorted(role_keys),
        "partnerId": partner_id,
        "partnerName": _first_non_empty(user, "partnerName", "partner_name"),
        "dept": {
            "deptId": _first_non_empty(dept, "deptId", "dept_id")
            or _first_non_empty(user, "deptId", "dept_id"),
            "deptName": _first_non_empty(dept, "deptName", "dept_name"),
        },
        "site": _site_payload(user, dept),
        "permissions": [str(item) for item in permissions if item not in (None, "")],
    }


def _context_error(
    status: str,
    message: str,
    *,
    errors: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "status": status,
        "context": {},
        "raw": {},
        "message": message,
        "errors": errors or [],
    }


def _role_keys(roles: list[Any], role_objects: list[Any]) -> set[str]:
    keys: set[str] = set()
    for role in roles:
        if isinstance(role, str) and role.strip():
            keys.add(role.strip())
    for role in role_objects:
        if isinstance(role, dict):
            for key in ("roleKey", "role_key"):
                value = role.get(key)
                if value not in (None, ""):
                    keys.add(str(value))
        else:
            value = getattr(role, "role_key", None)
            if value not in (None, ""):
                keys.add(str(value))
    return keys


def _is_admin(user: dict[str, Any], role_keys: set[str]) -> bool:
    return bool(user.get("admin")) or "admin" in role_keys or str(user.get("userId")) == "1"


def _site_payload(user: dict[str, Any], dept: dict[str, Any]) -> dict[str, Any]:
    return {
        key: value
        for key, value in {
            "siteId": _first_non_empty(user, "siteId", "receiveSiteId")
            or _first_non_empty(dept, "siteId", "receiveSiteId"),
            "siteName": _first_non_empty(user, "siteName", "receiveSiteName")
            or _first_non_empty(dept, "siteName", "receiveSiteName"),
        }.items()
        if value not in (None, "")
    }


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _first_non_empty(source: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = source.get(key)
        if value not in (None, ""):
            return value
    return None
