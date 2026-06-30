"""采购系统 HTTP transport 和共享请求工具。"""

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


class ProcurementHttpTransport:
    def __init__(self, base_url: str, token: str | None = None, timeout: float = 60.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout

    def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        headers = dict(kwargs.pop("headers", {}) or {})
        if not self.token:
            raise ValueError(f"{method} {path} requires token")
        headers = _correlation_headers(headers)
        headers["Authorization"] = _bearer_authorization(self.token)

        try:
            with httpx.Client(base_url=self.base_url, timeout=self.timeout, trust_env=False) as client:
                response = client.request(method, path, headers=headers, **kwargs)
        except httpx.TimeoutException as exc:
            raise ProcurementApiError(method, path, 504, f"ERP request timed out: {exc}") from exc
        except httpx.RequestError as exc:
            raise ProcurementApiError(method, path, 502, f"ERP request failed: {exc}") from exc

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
