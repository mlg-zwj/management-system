"""Reusable HTTP client for the LAN scheduling system."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

import httpx


class SchedulingApiError(RuntimeError):
    def __init__(self, method: str, path: str, status_code: int, message: str) -> None:
        super().__init__(f"{method} {path} failed ({status_code}): {message}")
        self.method = method
        self.path = path
        self.status_code = status_code
        self.message = message


class SchedulingApiClient:
    def __init__(
        self,
        base_url: str,
        token: str | None = None,
        timeout: float = 60.0,
        write_timeout: float | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout
        self.write_timeout = write_timeout or timeout

    def list_orders(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/scheduling/api/order-scheduling/orders/", params=_clean(params))

    def list_parts(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/scheduling/api/order-scheduling/parts/", params=_clean(params))

    def list_operations(self, **params: Any) -> dict[str, Any]:
        if params.get("part") not in (None, "") and params.get("item") in (None, ""):
            params["item"] = params.pop("part")
        return self._request("GET", "/scheduling/api/order-scheduling/operations/", params=_clean(params))

    def list_machine_schedule(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/scheduling/api/machine-schedule/", params=_clean(params))

    def list_outsource_suppliers(self, **params: Any) -> dict[str, Any]:
        return self._request(
            "GET",
            "/scheduling/api/machine-schedule/outsource-suppliers/",
            params=_clean(params),
        )

    def preview_preplan(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request(
            "POST",
            "/scheduling/api/preplan/preview/",
            json=_clean(payload),
            timeout=self.write_timeout,
        )

    def get_preplan_result(self, session_id: str) -> dict[str, Any]:
        return self._request(
            "GET",
            "/scheduling/api/preplan/result/",
            params=_clean({"session_id": session_id}),
        )

    def run_order_action(
        self,
        payload: dict[str, Any],
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/scheduling/api/order-scheduling/action/",
            json=_clean(payload),
            headers=_idempotency_headers(idempotency_key),
            timeout=self.write_timeout,
        )

    def run_batch_action(
        self,
        payload: dict[str, Any],
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/scheduling/api/order-scheduling/batch-action/",
            json=_clean(payload),
            headers=_idempotency_headers(idempotency_key),
            timeout=self.write_timeout,
        )

    def outsource_operation(
        self,
        payload: dict[str, Any],
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/scheduling/api/machine-schedule/outsource/",
            json=_clean(payload),
            headers=_idempotency_headers(idempotency_key),
            timeout=self.write_timeout,
        )

    def preview_route_adjustment(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request(
            "POST",
            "/scheduling/api/route-adjustment/preview/",
            json=_clean(payload),
            timeout=self.write_timeout,
        )

    def apply_route_adjustment(
        self,
        payload: dict[str, Any],
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/scheduling/api/route-adjustment/apply/",
            json=_clean(payload),
            headers=_idempotency_headers(idempotency_key),
            timeout=self.write_timeout,
        )

    def move_gantt_item(
        self,
        payload: dict[str, Any],
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/scheduling/api/gantt/move/",
            json=_clean(payload),
            headers=_idempotency_headers(idempotency_key),
            timeout=self.write_timeout,
        )

    def get_monitor_data(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/scheduling/api/monitor/data/", params=_clean(params))

    def get_urgent_orders(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/scheduling/api/urgent-orders/", params=_clean(params))

    def analyze_insertion_impact(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request(
            "POST",
            "/scheduling/api/insertion-impact/",
            json=_clean(payload),
            timeout=self.write_timeout,
        )

    def schedule_urgent_order(
        self,
        payload: dict[str, Any],
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/scheduling/api/urgent-order/schedule/",
            json=_clean(payload),
            headers=_idempotency_headers(idempotency_key),
            timeout=self.write_timeout,
        )

    def list_exceptions(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/scheduling/api/exceptions/", params=_clean(params))

    def report_exception(
        self,
        payload: dict[str, Any],
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/scheduling/api/exceptions/",
            json=_clean(payload),
            headers=_idempotency_headers(idempotency_key),
            timeout=self.write_timeout,
        )

    def get_machine_schedule_detail(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/scheduling/api/machine-schedule/detail/", params=_clean(params))

    def list_business_molds(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/scheduling/api/business/molds/", params=_clean(params))

    def list_business_tasks(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/scheduling/api/business/tasks/", params=_clean(params))

    def list_business_parts(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/scheduling/api/business/parts/", params=_clean(params))

    def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        headers = dict(kwargs.pop("headers", {}) or {})
        idempotency_key = str(kwargs.pop("idempotency_key", "") or "").strip()
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        headers = _correlation_headers(headers)
        if self.token:
            headers["Authorization"] = _bearer_authorization(self.token)

        with httpx.Client(base_url=self.base_url, timeout=self.timeout, trust_env=False) as client:
            response = client.request(method, path, headers=headers, **kwargs)

        try:
            payload = response.json()
        except ValueError:
            payload = {"message": response.text}

        if response.status_code >= 400 or _is_error_payload(payload):
            message = str(
                payload.get("error")
                or payload.get("msg")
                or payload.get("message")
                or response.text
            )
            raise SchedulingApiError(method, path, response.status_code, message)

        return payload if isinstance(payload, dict) else {"data": payload}


def _is_error_payload(payload: Any) -> bool:
    if not isinstance(payload, dict):
        return False
    code = payload.get("code")
    success = payload.get("success")
    return bool(payload.get("error")) or (code is not None and code != 200) or success is False


def _bearer_authorization(token: str) -> str:
    token = token.strip()
    scheme, _, value = token.partition(" ")
    if scheme.lower() == "bearer" and value.strip():
        return f"Bearer {value.strip()}"
    return f"Bearer {token}"


def _idempotency_headers(idempotency_key: str | None) -> dict[str, str]:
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


def _clean(values: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in values.items() if value not in (None, "")}
