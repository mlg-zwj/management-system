"""Procurement action skills that call authoritative ERP APIs."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any

import httpx

from backend.app.workflow.procurement.client import ProcurementApiClient, ProcurementApiError


ROLE_BUYER = frozenset(
    {
        "admin",
        "purchaser",
        "buyer",
        "purchase_manager",
        "procurement_manager",
        "purchase_staff",
        "purchase_user",
        "entrust_purchase_manager",
        "entrust_purchase_user",
    }
)
ROLE_SUPPLIER = frozenset(
    {
        "supplier",
        "supplier_user",
        "supplier_manager",
        "entrust_supplier",
        "entrust_supplier_user",
    }
)
ROLE_FOLLOWUP = ROLE_BUYER | ROLE_SUPPLIER | frozenset(
    {
        "warehouse",
        "warehouse_user",
        "warehouse_staff",
        "warehouse_manager",
        "entrust_warehouse_user",
        "quality",
        "quality_user",
        "quality_manager",
        "qc",
        "qc_user",
        "inspector",
    }
)
SUPPLIER_REPLY_TYPES = frozenset({"quote_submit", "accept_order", "reject_order"})


@dataclass(frozen=True, slots=True)
class ProcurementActionSkillSpec:
    name: str
    description: str
    erp_path: str
    allowed_role_keys: frozenset[str]
    idempotency_fields: tuple[str, ...]
    failure_policy: str
    required_groups: tuple[tuple[str, ...], ...]
    action_types: tuple[str, ...] = ()


PROCUREMENT_ACTION_SKILLS: dict[str, ProcurementActionSkillSpec] = {
    "dispatch_quote": ProcurementActionSkillSpec(
        name="dispatch_quote",
        description="创建或发布 ERP 供应商询价协同派发。",
        erp_path="/api/agent/procurement/actions/dispatch-quote",
        allowed_role_keys=ROLE_BUYER,
        idempotency_fields=("requestKey", "sourceType", "sourceId"),
        failure_policy="ERP 鉴权或写入失败时不更新 Agent 本地业务状态，只返回失败原因。",
        required_groups=(
            (
                "requestKey",
                "request_key",
                "sourceId",
                "source_id",
                "sourceNo",
                "source_no",
                "groupId",
                "group_id",
                "orderId",
                "order_id",
            ),
            (
                "suppliers",
                "selectedSuppliers",
                "selected_suppliers",
                "supplierIds",
                "supplier_ids",
                "supplierId",
                "supplier_id",
                "supplierCode",
                "supplier_code",
            ),
        ),
    ),
    "submit_quote_results": ProcurementActionSkillSpec(
        name="submit_quote_results",
        description="采购员把已收集报价提交给 ERP 比价/供应商决策。",
        erp_path="/api/agent/procurement/actions/quote-results",
        allowed_role_keys=ROLE_BUYER,
        idempotency_fields=("eventId", "requestKey", "orderId", "groupId"),
        failure_policy="提交失败时保留对话事件，不关闭供应商报价任务。",
        required_groups=(
            ("requestKey", "request_key", "orderId", "order_id", "groupId", "group_id", "groupNo", "group_no"),
            (
                "quoteResults",
                "quote_results",
                "quotes",
                "supplierQuotes",
                "supplier_quotes",
                "detailsWithQuotes",
                "details_with_quotes",
            ),
        ),
    ),
    "award_supplier_acceptance": ProcurementActionSkillSpec(
        name="award_supplier_acceptance",
        description="ERP 比价后触发正式供应商接单确认。",
        erp_path="/api/agent/procurement/actions/award",
        allowed_role_keys=ROLE_BUYER,
        idempotency_fields=("requestKey", "orderId", "groupId", "supplierId"),
        failure_policy="ERP 未确认 award 前，不进入正式接单阶段。",
        required_groups=(
            ("requestKey", "request_key", "orderId", "order_id", "groupId", "group_id", "groupNo", "group_no"),
            (
                "suppliers",
                "selectedSuppliers",
                "selected_suppliers",
                "supplierId",
                "supplier_id",
                "supplierCode",
                "supplier_code",
                "partnerId",
                "partner_id",
            ),
        ),
    ),
    "supplier_reply": ProcurementActionSkillSpec(
        name="supplier_reply",
        description="供应商提交报价、接单或拒单回复。",
        erp_path="/api/agent/procurement/actions/supplier-reply",
        allowed_role_keys=ROLE_SUPPLIER,
        idempotency_fields=("eventId", "dispatchId", "orderSupplierId"),
        failure_policy="ERP 拒绝或 token 不匹配时，回复不写入权威状态。",
        required_groups=(
            ("dispatchId", "dispatch_id", "orderSupplierId", "order_supplier_id"),
            ("reply", "accepted", "replyType", "reply_type"),
        ),
        action_types=tuple(sorted(SUPPLIER_REPLY_TYPES)),
    ),
    "supplier_exception": ProcurementActionSkillSpec(
        name="supplier_exception",
        description="供应商上报延期、缺料或交付异常。",
        erp_path="/api/agent/procurement/actions/exceptions",
        allowed_role_keys=ROLE_SUPPLIER,
        idempotency_fields=("eventId", "dispatchId", "orderSupplierId", "taskId"),
        failure_policy="异常回调失败时由 ERP/Agent outbox 或后续重试处理。",
        required_groups=(
            ("dispatchId", "dispatch_id", "orderSupplierId", "order_supplier_id", "taskId", "task_id"),
            ("reason", "exception.reason", "payload.reason", "remark"),
        ),
    ),
    "followup_status": ProcurementActionSkillSpec(
        name="followup_status",
        description="提交跟单提醒、跟单状态或采购人员交付异常上报。",
        erp_path="/api/agent/procurement/actions/followups",
        allowed_role_keys=ROLE_FOLLOWUP,
        idempotency_fields=("eventId", "taskId", "dispatchId", "orderSupplierId"),
        failure_policy="跟单状态以 ERP 返回为准，Agent 只显示本次调用结果。",
        required_groups=(
            ("taskId", "task_id", "dispatchId", "dispatch_id", "orderSupplierId", "order_supplier_id"),
            ("eventType", "event_type", "status", "followupStatus", "followup_status", "action", "message"),
        ),
    ),
}


def available_procurement_action_specs() -> list[dict[str, Any]]:
    return [
        {
            "name": spec.name,
            "description": spec.description,
            "erpPath": spec.erp_path,
            "allowedRoleKeys": sorted(spec.allowed_role_keys),
            "idempotencyFields": list(spec.idempotency_fields),
            "requiredAnyGroups": [list(group) for group in spec.required_groups],
            "actionTypes": list(spec.action_types),
            "failurePolicy": spec.failure_policy,
        }
        for spec in PROCUREMENT_ACTION_SKILLS.values()
    ]


def run_procurement_action_skill(
    *,
    skill_name: str,
    base_url: str | None,
    token: str | None,
    payload: dict[str, Any] | None = None,
    timeout: float = 60.0,
) -> dict[str, Any]:
    """Run a procurement write action through ERP, never local state."""

    spec = PROCUREMENT_ACTION_SKILLS.get(skill_name)
    request_payload = dict(payload or {})
    if spec is None:
        return _action_error(
            skill_name=skill_name,
            status="unknown_skill",
            message=f"未定义采购 action skill：{skill_name}。",
            payload=request_payload,
        )
    request_payload = _normalize_action_payload(spec, request_payload)
    if not (base_url or "").strip():
        return _action_error(
            skill_name=skill_name,
            status="missing_config",
            message="尚未配置 ERP 地址，不能执行采购写操作。",
            payload=request_payload,
        )
    if not (token or "").strip():
        return _action_error(
            skill_name=skill_name,
            status="missing_token",
            message="采购写操作必须携带 ERP 登录 token，由 ERP 按当前用户角色鉴权。",
            payload=request_payload,
        )

    validation_errors = _validate_action_payload(spec, request_payload)
    if validation_errors:
        return _action_error(
            skill_name=skill_name,
            status="invalid_payload",
            message="采购动作缺少必要业务字段，已停止调用 ERP，避免越过流程或写错单据。",
            payload=request_payload,
            errors=validation_errors,
        )
    role_error = _validate_role_context(spec, request_payload)
    if role_error is not None:
        return _action_error(
            skill_name=skill_name,
            status="role_mismatch",
            message="当前 ERP 角色上下文不允许执行该采购动作，已停止调用 ERP。",
            payload=request_payload,
            errors=[role_error],
        )

    idempotency_key = _idempotency_key(spec, request_payload)
    try:
        client = ProcurementApiClient(base_url.strip(), token=token, timeout=timeout)
        response = client.call_agent_procurement_endpoint(
            spec.erp_path,
            {
                **request_payload,
                "skillName": spec.name,
                "idempotencyKey": idempotency_key,
            },
            idempotency_key=idempotency_key,
        )
    except ProcurementApiError as exc:
        status = "erp_error"
        message = exc.message
        if exc.status_code in {401, 403}:
            status = "erp_auth_error"
            message = "ERP 已拒绝本次采购动作，请确认当前用户角色、供应商绑定或站点权限。"
        elif exc.status_code == 404:
            status = "erp_endpoint_missing"
            message = f"ERP 尚未开放 {spec.erp_path}，无法执行 {spec.name}。"
        return _action_error(
            skill_name=skill_name,
            status=status,
            message=message,
            payload=request_payload,
            errors=[
                {
                    "step": f"erp.procurement.{skill_name}",
                    "method": exc.method,
                    "path": exc.path,
                    "statusCode": exc.status_code,
                    "error": exc.message,
                }
            ],
            idempotency_key=idempotency_key,
        )
    except (ValueError, httpx.HTTPError) as exc:
        return _action_error(
            skill_name=skill_name,
            status="connection_error",
            message=f"调用 ERP 采购动作失败：{exc}",
            payload=request_payload,
            errors=[{"step": f"erp.procurement.{skill_name}", "error": str(exc)}],
            idempotency_key=idempotency_key,
        )

    return {
        "status": "ok",
        "skillName": skill_name,
        "erpPath": spec.erp_path,
        "idempotencyKey": idempotency_key,
        "request": request_payload,
        "response": response,
        "errors": [],
    }


def _idempotency_key(spec: ProcurementActionSkillSpec, payload: dict[str, Any]) -> str:
    explicit = _first_value(payload, "eventId", "event_id", "idempotencyKey", "idempotency_key")
    if explicit:
        return str(explicit)
    parts = [spec.name]
    for field in spec.idempotency_fields:
        value = _first_value(payload, field, _snake_case(field))
        if value not in (None, ""):
            parts.append(str(value))
    if len(parts) > 1:
        return "|".join(parts)
    fingerprint = hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")
    ).hexdigest()[:24]
    return f"{spec.name}|{fingerprint}"


def _normalize_action_payload(
    spec: ProcurementActionSkillSpec,
    payload: dict[str, Any],
) -> dict[str, Any]:
    if spec.name != "supplier_reply":
        return payload
    reply_type = _supplier_reply_type(payload)
    if not reply_type:
        return payload
    next_payload = dict(payload)
    if not _has_any(payload, "replyType", "reply_type", "actionType", "action_type"):
        next_payload["replyType"] = reply_type
    return next_payload


def _validate_action_payload(
    spec: ProcurementActionSkillSpec,
    payload: dict[str, Any],
) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    for group in spec.required_groups:
        if not _has_any(payload, *group):
            errors.append(
                {
                    "step": f"validate.procurement.{spec.name}",
                    "code": "missing_required_business_field",
                    "requiredAny": list(group),
                }
            )
    if spec.name == "supplier_reply":
        reply_type = _supplier_reply_type(payload)
        if reply_type not in SUPPLIER_REPLY_TYPES:
            errors.append(
                {
                    "step": "validate.procurement.supplier_reply",
                    "code": "invalid_reply_type",
                    "allowed": sorted(SUPPLIER_REPLY_TYPES),
                }
            )
        elif reply_type == "quote_submit" and not _has_any(
            payload,
            "finalConfirmedPrice",
            "totalPrice",
            "quoteAmount",
            "linePrices",
            "reply.finalConfirmedPrice",
            "reply.totalPrice",
            "reply.quoteAmount",
            "reply.linePrices",
        ):
            errors.append(
                {
                    "step": "validate.procurement.supplier_reply",
                    "code": "missing_quote_price",
                    "requiredAny": [
                        "finalConfirmedPrice",
                        "totalPrice",
                        "quoteAmount",
                        "linePrices",
                        "reply.finalConfirmedPrice",
                        "reply.linePrices",
                    ],
                }
            )
    return errors


def _validate_role_context(
    spec: ProcurementActionSkillSpec,
    payload: dict[str, Any],
) -> dict[str, Any] | None:
    context = payload.get("erpContext") if isinstance(payload.get("erpContext"), dict) else {}
    role_keys = _string_set(context.get("roleKeys"))
    if not role_keys:
        return None
    allowed = set(spec.allowed_role_keys)
    if role_keys.isdisjoint(allowed):
        return {
            "step": f"validate.procurement.{spec.name}.role",
            "code": "role_mismatch",
            "roleKeys": sorted(role_keys),
            "allowedRoleKeys": sorted(allowed),
        }
    return None


def _supplier_reply_type(payload: dict[str, Any]) -> str | None:
    explicit = _first_path(
        payload,
        "replyType",
        "reply_type",
        "actionType",
        "action_type",
        "reply.replyType",
        "reply.reply_type",
        "reply.actionType",
        "reply.action_type",
    )
    mapped = _map_supplier_reply_type(explicit)
    if mapped:
        return mapped

    accepted = _first_path(payload, "reply.accepted", "accepted")
    if accepted is False:
        return "reject_order"

    stage = str(_first_path(payload, "stage", "reply.stage") or "").strip().lower()
    if stage in {"quote", "inquiry", "询价", "报价"}:
        return "quote_submit"
    requires_price = _first_path(payload, "requiresPrice", "requires_price", "reply.requiresPrice")
    if requires_price is True:
        return "quote_submit"
    if _has_any(
        payload,
        "finalConfirmedPrice",
        "totalPrice",
        "quoteAmount",
        "linePrices",
        "reply.finalConfirmedPrice",
        "reply.totalPrice",
        "reply.quoteAmount",
        "reply.linePrices",
    ):
        return "quote_submit"
    if accepted is True:
        return "accept_order"
    return None


def _map_supplier_reply_type(value: Any) -> str | None:
    normalized = str(value or "").strip().lower()
    normalized = normalized.replace(".", "_").replace("-", "_")
    mapping = {
        "quote": "quote_submit",
        "quote_submit": "quote_submit",
        "supplier_quote": "quote_submit",
        "supplier_quote_submit": "quote_submit",
        "procurement_supplier_quote_submit": "quote_submit",
        "accept": "accept_order",
        "accepted": "accept_order",
        "accept_order": "accept_order",
        "order_accept": "accept_order",
        "order_accepted": "accept_order",
        "reject": "reject_order",
        "rejected": "reject_order",
        "reject_order": "reject_order",
        "order_reject": "reject_order",
        "order_rejected": "reject_order",
    }
    return mapping.get(normalized)


def _action_error(
    *,
    skill_name: str,
    status: str,
    message: str,
    payload: dict[str, Any],
    errors: list[dict[str, Any]] | None = None,
    idempotency_key: str | None = None,
) -> dict[str, Any]:
    return {
        "status": status,
        "skillName": skill_name,
        "idempotencyKey": idempotency_key,
        "request": payload,
        "response": {},
        "message": message,
        "errors": errors or [],
    }


def _first_value(payload: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in payload and payload.get(key) not in (None, ""):
            return payload.get(key)
    return None


def _first_path(payload: dict[str, Any], *paths: str) -> Any:
    for path in paths:
        current: Any = payload
        for part in path.split("."):
            if not isinstance(current, dict) or part not in current:
                current = None
                break
            current = current.get(part)
        if _has_present_value(current):
            return current
    return None


def _has_any(payload: dict[str, Any], *paths: str) -> bool:
    return any(_first_path(payload, path) is not None for path in paths)


def _has_present_value(value: Any) -> bool:
    if value in (None, ""):
        return False
    if isinstance(value, (list, dict)) and not value:
        return False
    return True


def _string_set(value: Any) -> set[str]:
    if not isinstance(value, list | tuple | set):
        return set()
    return {str(item).strip() for item in value if str(item or "").strip()}


def _snake_case(value: str) -> str:
    result = []
    for char in value:
        if char.isupper():
            result.append("_")
            result.append(char.lower())
        else:
            result.append(char)
    return "".join(result).strip("_")
