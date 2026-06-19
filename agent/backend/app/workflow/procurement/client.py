"""采购系统 HTTP 接口的可复用客户端封装。"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx


class ProcurementApiError(RuntimeError):
    def __init__(self, method: str, path: str, status_code: int, message: str) -> None:
        super().__init__(f"{method} {path} failed ({status_code}): {message}")
        self.method = method
        self.path = path
        self.status_code = status_code
        self.message = message


class ProcurementApiClient:
    def __init__(self, base_url: str, token: str | None = None, timeout: float = 60.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout

    def parse_design_file(self, file_path: str | Path, sheet_type: str) -> dict[str, Any]:
        path = Path(file_path)
        with path.open("rb") as file:
            files = {"file": (_display_filename(path.name), file)}
            return self._request(
                "POST",
                "/design/upload/parse",
                data={"sheetType": sheet_type},
                files=files,
            )

    def upload_mold_repair_drawing(
        self,
        file_path: str | Path,
        original_filename: str | None = None,
    ) -> dict[str, Any]:
        path = Path(file_path)
        upload_filename = _display_filename(original_filename or path.name)
        with path.open("rb") as file:
            files = {"file": (upload_filename, file)}
            return self._request("POST", "/design/upload/mold-repair", files=files)

    def import_mold_zip(
        self,
        file_path: str | Path,
        original_filename: str | None = None,
    ) -> dict[str, Any]:
        path = Path(file_path)
        upload_filename = _display_filename(original_filename or path.name)
        with path.open("rb") as file:
            files = {"file": (upload_filename, file, "application/zip")}
            return self._request("POST", "/system/mold/import-zip", files=files)

    def get_mold_import_task(self, task_id: str) -> dict[str, Any]:
        return self._request("GET", f"/system/mold/import-task/{task_id}")

    def list_work_order_candidates(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/production/workOrder/candidates", params=_clean(params))

    def generate_work_orders(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/production/workOrder/generate", json=payload)

    def ai_check(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/design/upload/ai-check", json=payload)

    def confirm_import(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/design/upload/confirm-import", json=payload)

    def get_design_order(self, request_id: int) -> dict[str, Any]:
        return self._request("GET", f"/design/order/{request_id}")

    def list_design_orders(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/design/order/list", params=_clean(params))

    def approve_design_order(
        self,
        request_id: int,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        headers = _idempotency_headers(idempotency_key)
        return self._request("POST", f"/design/order/{request_id}/approve", headers=headers)

    def reject_design_order(
        self,
        request_id: int,
        payload: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        headers = _idempotency_headers(idempotency_key)
        return self._request("POST", f"/design/order/{request_id}/reject", json=payload or {}, headers=headers)

    def get_approval_request(self, request_id: int) -> dict[str, Any]:
        return self._request("GET", f"/purchase/approval/request/{request_id}")

    def list_approval_todos(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/purchase/approval/todo/list", params=_clean(params))

    def approve_purchase_request(self, payload: dict[str, Any]) -> dict[str, Any]:
        headers = _idempotency_headers(
            payload.get("idempotencyKey") or payload.get("idempotency_key")
        )
        return self._request("POST", "/purchase/approval/approve", json=payload, headers=headers)

    def reject_purchase_request(self, payload: dict[str, Any]) -> dict[str, Any]:
        headers = _idempotency_headers(
            payload.get("idempotencyKey") or payload.get("idempotency_key")
        )
        return self._request("POST", "/purchase/approval/reject", json=payload, headers=headers)

    def get_split_detail(self, request_id: int) -> dict[str, Any]:
        return self._request("GET", f"/purchase/workbench/split/{request_id}")

    def list_split_requests(self) -> dict[str, Any]:
        return self._request("GET", "/purchase/workbench/split/list")

    def confirm_split(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/purchase/workbench/split/confirm", json=payload)

    def list_receive_sites(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/purchase/receiveSite/list", params=_clean(params))

    def list_decisions(self) -> dict[str, Any]:
        return self._request("GET", "/purchase/decision/list")

    def get_decision(self, group_id: int, supplier_id: int | None = None) -> dict[str, Any]:
        params = {"supplierId": supplier_id} if supplier_id is not None else None
        return self._request("GET", f"/purchase/decision/{group_id}", params=params)

    def preview_decision_route(
        self,
        group_id: int,
        supplier_ids: list[int] | None = None,
    ) -> dict[str, Any]:
        params = {"supplierIds": supplier_ids} if supplier_ids else None
        return self._request("GET", f"/purchase/decision/{group_id}/route-preview", params=params)

    def confirm_decision(self, group_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"/purchase/decision/{group_id}/confirm", json=payload)

    def create_order(self, group_id: int) -> dict[str, Any]:
        return self._request("POST", f"/purchase/decision/{group_id}/create-order")

    def get_order(self, order_id: int) -> dict[str, Any]:
        return self._request("GET", f"/purchase/order/{order_id}")

    def query_procurement(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/ai/procurement/query", json=payload)

    def query_outsource(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/ai/outsource/query", json=payload)

    def run_outsource_action(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/ai/outsource/action", json=payload)

    def query_warehouse_inventory(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/api/ai/warehouse/query", json=payload)

    def query_part_status(
        self,
        *,
        mold_no: str,
        part_no: str,
        project_no: str | None = None,
    ) -> dict[str, Any]:
        return self._request(
            "GET",
            "/part-status/query",
            params=_clean(
                {
                    "moldNo": mold_no,
                    "partNo": part_no,
                    "projectNo": project_no,
                }
            ),
        )

    def list_procurement_suppliers(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/api/ai/procurement/suppliers", params=_clean(params))

    def current_user_context(self) -> dict[str, Any]:
        """Read ERP current-user identity and permission context."""

        return self._request("GET", "/getInfo")

    def get_user_auth_roles(self, user_id: int) -> dict[str, Any]:
        return self._request("GET", f"/system/user/authRole/{user_id}")

    def update_user_auth_roles(
        self,
        user_id: int,
        role_ids: str | list[int] | tuple[int, ...],
    ) -> dict[str, Any]:
        role_ids_text = (
            role_ids
            if isinstance(role_ids, str)
            else ",".join(str(item) for item in role_ids)
        )
        return self._request(
            "PUT",
            "/system/user/authRole",
            params={"userId": user_id, "roleIds": role_ids_text},
        )

    def get_system_role(self, role_id: int) -> dict[str, Any]:
        return self._request("GET", f"/system/role/{role_id}")

    def get_role_menu_treeselect(self, role_id: int) -> dict[str, Any]:
        return self._request("GET", f"/system/menu/roleMenuTreeselect/{role_id}")

    def update_system_role(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("PUT", "/system/role", json=payload)

    def call_agent_procurement_endpoint(
        self,
        path: str,
        payload: dict[str, Any],
        *,
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        """Call an ERP system-to-system procurement Agent endpoint.

        These endpoints are the only write boundary used by procurement action
        skills. ERP remains responsible for role checks and authoritative state.
        """

        headers = {}
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
            headers["x-idempotency-key"] = idempotency_key
        return self._request("POST", path, json=payload, headers=headers)

    def list_orders(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/purchase/order/list", params=_clean(params))

    def list_order_details(self, order_id: int) -> dict[str, Any]:
        return self._request("GET", f"/purchase/order/detail/list/{order_id}")

    def list_delivery_plans(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/purchase/delivery-plan/list", params=_clean(params))

    def split_delivery_plan(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/purchase/delivery-plan/split", json=payload)

    def list_arrivals(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/purchase/arrival-confirm/list", params=_clean(params))

    def get_arrival(self, delivery_id: int) -> dict[str, Any]:
        return self._request("GET", f"/purchase/arrival-confirm/{delivery_id}")

    def confirm_arrival(self, delivery_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request(
            "POST",
            f"/purchase/arrival-confirm/{delivery_id}/confirm",
            json=payload,
        )

    def list_inbounds(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/material/inbound/list", params=_clean(params))

    def create_inbound(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/material/inbound", json=payload)

    def confirm_inbound(self, inbound_id: int) -> dict[str, Any]:
        return self._request("PUT", f"/material/inbound/{inbound_id}/confirm")

    def list_supplier_delivery_available_details(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/supplier/delivery/available-details", params=_clean(params))

    def list_purchase_supplier_deliveries(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/purchase/supplier-delivery/list", params=_clean(params))

    def get_purchase_supplier_delivery(self, delivery_id: int) -> dict[str, Any]:
        return self._request("GET", f"/purchase/supplier-delivery/{delivery_id}")

    def create_supplier_delivery(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/supplier/delivery", json=payload)

    def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        headers = dict(kwargs.pop("headers", {}) or {})
        if not self.token:
            raise ValueError(f"{method} {path} requires token")
        headers = _correlation_headers(headers)
        headers["Authorization"] = _bearer_authorization(self.token)

        with httpx.Client(base_url=self.base_url, timeout=self.timeout, trust_env=False) as client:
            response = client.request(method, path, headers=headers, **kwargs)

        try:
            payload = response.json()
        except ValueError:
            payload = {"msg": response.text}

        if response.status_code >= 400 or _is_error_payload(payload):
            message = str(payload.get("msg") or payload.get("message") or response.text)
            raise ProcurementApiError(method, path, response.status_code, message)

        if isinstance(payload, dict) and "data" in payload:
            data = payload["data"]
            return data if isinstance(data, dict) else {"data": data}
        return payload if isinstance(payload, dict) else {"data": payload}


def _is_error_payload(payload: Any) -> bool:
    if not isinstance(payload, dict):
        return False
    code = payload.get("code")
    success = payload.get("success")
    return (code is not None and code != 200) or success is False


def _bearer_authorization(token: str) -> str:
    token = token.strip()
    scheme, _, value = token.partition(" ")
    if scheme.lower() == "bearer" and value.strip():
        return f"Bearer {value.strip()}"
    return f"Bearer {token}"


def _clean(values: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in values.items() if value is not None}


def _idempotency_headers(idempotency_key: Any) -> dict[str, str]:
    key = str(idempotency_key or "").strip()
    if not key:
        return {}
    return {"Idempotency-Key": key, "x-idempotency-key": key}


def _correlation_headers(headers: dict[str, str]) -> dict[str, str]:
    correlation_id = (
        _header_value(headers, "x-correlation-id")
        or _header_value(headers, "x-trace-id")
        or str(uuid4())
    ).strip()
    for key in list(headers):
        if key.lower() in {"x-correlation-id", "x-trace-id"}:
            headers.pop(key, None)
    headers["x-correlation-id"] = correlation_id
    headers["x-trace-id"] = correlation_id
    return headers


def _header_value(headers: dict[str, str], name: str) -> str:
    for key, value in headers.items():
        if key.lower() == name:
            return str(value or "").strip()
    return ""


def _display_filename(filename: str | Path) -> str:
    name = re.split(r"[\\/]", str(filename or ""))[-1].strip()
    while True:
        cleaned = re.sub(r"^[0-9a-fA-F]{32}_+", "", name)
        if cleaned == name:
            return cleaned or "design_upload"
        name = cleaned
