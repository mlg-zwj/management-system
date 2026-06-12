"""Reusable HTTP client for the LAN scheduling system."""

from __future__ import annotations

from typing import Any

import httpx


class SchedulingApiError(RuntimeError):
    def __init__(self, method: str, path: str, status_code: int, message: str) -> None:
        super().__init__(f"{method} {path} failed ({status_code}): {message}")
        self.method = method
        self.path = path
        self.status_code = status_code
        self.message = message


class SchedulingApiClient:
    def __init__(self, base_url: str, token: str | None = None, timeout: float = 60.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout

    def list_orders(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/scheduling/api/order-scheduling/orders/", params=_clean(params))

    def list_parts(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/scheduling/api/order-scheduling/parts/", params=_clean(params))

    def list_operations(self, **params: Any) -> dict[str, Any]:
        if params.get("part") and not params.get("item"):
            params = {**params, "item": params.get("part")}
            params.pop("part", None)
        return self._request("GET", "/scheduling/api/order-scheduling/operations/", params=_clean(params))

    def list_machine_schedule(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/scheduling/api/machine-schedule/", params=_clean(params))

    def preview_preplan(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/scheduling/api/preplan/preview/", json=_clean(payload))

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
            idempotency_key=idempotency_key,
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
            idempotency_key=idempotency_key,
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
            idempotency_key=idempotency_key,
        )

    def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        headers = dict(kwargs.pop("headers", {}) or {})
        idempotency_key = str(kwargs.pop("idempotency_key", "") or "").strip()
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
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


def _clean(values: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in values.items() if value not in (None, "")}
